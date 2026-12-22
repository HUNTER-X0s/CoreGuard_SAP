from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from backend.app.config import ROOT_DIR, get_settings


class McpToolDescriptor(dict):
    pass


def _parse_tools(resp: Any) -> list[dict[str, Any]]:
    tools: list[dict[str, Any]] = []
    for tool in resp.tools:
        schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None) or {}
        tools.append(
            {
                "name": tool.name,
                "description": tool.description or "",
                "inputSchema": schema,
            }
        )
    return tools


def _parse_tool_result(result: Any) -> dict[str, Any]:
    text_chunks: list[str] = []
    for block in result.content:
        txt = getattr(block, "text", None)
        if txt:
            text_chunks.append(txt)
    raw_text = "\n".join(text_chunks).strip()
    try:
        parsed = json.loads(raw_text) if raw_text else {}
    except json.JSONDecodeError:
        parsed = {"raw_output": raw_text}
    if getattr(result, "isError", False):
        parsed["isError"] = True
    return parsed


def _build_server_params() -> tuple[StdioServerParameters, tuple[str, str]]:
    settings = get_settings()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)
    env["COREGUARD_AUDIT_DB_PATH"] = str(settings.audit_db_path)
    env["COREGUARD_CHROMA_DIR"] = str(settings.chroma_persist_dir)
    key = (str(settings.audit_db_path), str(settings.chroma_persist_dir))
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(settings.mcp_server_script))],
        env=env,
    )
    return params, key


class CoreGuardMcpSession:
    """Live MCP ClientSession wrapper executing dynamic list_tools and call_tool over stdio."""

    def __init__(self, session: ClientSession) -> None:
        self.session = session

    async def list_tools(self) -> tuple[list[dict[str, Any]], float]:
        t0 = time.perf_counter()
        resp = await self.session.list_tools()
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return _parse_tools(resp), latency_ms

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], float]:
        t0 = time.perf_counter()
        result = await self.session.call_tool(name, arguments=arguments)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return _parse_tool_result(result), latency_ms


class _WarmMcpWorker:
    """Owns a single persistent FastMCP stdio subprocess inside one asyncio task.

    Keeping stdio_client enter/exit inside a single task satisfies anyio cancel-scope affinity
    while eliminating the ~3.5-4.0s Python subprocess startup cost per request.
    """

    def __init__(self) -> None:
        self._queue: asyncio.Queue[tuple[str, dict[str, Any], asyncio.Future[Any]] | None] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._config_key: tuple[str, str] | None = None
        self._ready = asyncio.Event()
        self._start_error: BaseException | None = None
        self._lifecycle_lock = asyncio.Lock()

    def is_usable_for(self, loop: asyncio.AbstractEventLoop, config_key: tuple[str, str]) -> bool:
        return (
            self._task is not None
            and not self._task.done()
            and self._loop is loop
            and self._config_key == config_key
        )

    async def start(self) -> None:
        async with self._lifecycle_lock:
            loop = asyncio.get_running_loop()
            params, config_key = _build_server_params()
            if self.is_usable_for(loop, config_key):
                return
            await self._stop_unlocked()
            self._queue = asyncio.Queue()
            self._ready = asyncio.Event()
            self._start_error = None
            self._loop = loop
            self._config_key = config_key
            self._task = loop.create_task(self._run(params), name="coreguard-mcp-worker")
            await self._ready.wait()
            if self._start_error is not None:
                err = self._start_error
                await self._stop_unlocked()
                raise err

    async def _run(self, params: StdioServerParameters) -> None:
        try:
            async with stdio_client(params) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    # Pre-warm tools discovery, ML model, and ChromaDB inside the warm worker
                    await session.list_tools()
                    self._ready.set()
                    while True:
                        item = await self._queue.get()
                        if item is None:
                            break
                        op, payload, fut = item
                        if fut.cancelled():
                            continue
                        try:
                            t0 = time.perf_counter()
                            if op == "list_tools":
                                resp = await session.list_tools()
                                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                                if not fut.done():
                                    fut.set_result((_parse_tools(resp), latency_ms))
                            elif op == "call_tool":
                                res = await session.call_tool(
                                    str(payload["name"]),
                                    arguments=dict(payload["arguments"]),
                                )
                                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                                if not fut.done():
                                    fut.set_result((_parse_tool_result(res), latency_ms))
                            else:
                                if not fut.done():
                                    fut.set_exception(ValueError(f"Unknown MCP op: {op}"))
                        except BaseException as exc:  # noqa: BLE001
                            if not fut.done():
                                fut.set_exception(exc)
                            # Re-raise if session transport broke so worker exits cleanly and restarts next call
                            if not isinstance(exc, ValueError):
                                break
        except BaseException as exc:  # noqa: BLE001
            self._start_error = exc
            if not self._ready.is_set():
                self._ready.set()
        finally:
            while not self._queue.empty():
                pending = self._queue.get_nowait()
                if pending is not None and not pending[2].done():
                    pending[2].set_exception(RuntimeError("MCP worker stopped before completing request."))

    async def request(self, op: str, payload: dict[str, Any]) -> tuple[Any, float]:
        await self.start()
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[tuple[Any, float]] = loop.create_future()
        await self._queue.put((op, payload, fut))
        return await fut

    async def stop(self) -> None:
        async with self._lifecycle_lock:
            await self._stop_unlocked()

    async def _stop_unlocked(self) -> None:
        task = self._task
        self._task = None
        if task is not None and not task.done():
            await self._queue.put(None)
            try:
                await asyncio.wait_for(task, timeout=5.0)
            except (TimeoutError, asyncio.CancelledError):
                task.cancel()
        self._loop = None
        self._config_key = None


class _PooledMcpSession:
    """Drop-in CoreGuardMcpSession proxy backed by the persistent warm stdio MCP worker."""

    def __init__(self, worker: _WarmMcpWorker) -> None:
        self._worker = worker

    async def list_tools(self) -> tuple[list[dict[str, Any]], float]:
        return await self._worker.request("list_tools", {})

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], float]:
        return await self._worker.request("call_tool", {"name": name, "arguments": arguments})


_WARM_WORKER: _WarmMcpWorker | None = None
_WARM_POOL_ENABLED = False


async def start_warm_mcp_pool() -> None:
    """Start and pre-warm the persistent FastMCP stdio subprocess (called from FastAPI lifespan)."""
    global _WARM_WORKER, _WARM_POOL_ENABLED
    _WARM_POOL_ENABLED = True
    _WARM_WORKER = _WarmMcpWorker()
    await _WARM_WORKER.start()
    # Warm ML bundle and ChromaDB collection inside the persistent subprocess so first UI click is fast
    try:
        await _WARM_WORKER.request(
            "call_tool",
            {
                "name": "search_clean_core_rag",
                "arguments": {"query": "KONV BSEG VBUK ACDOCA MATDOC", "top_k": 1},
            },
        )
        await _WARM_WORKER.request(
            "call_tool",
            {
                "name": "predict_migration_and_risk_ml",
                "arguments": {
                    "nested_loop_depth": 0,
                    "obsolete_table_density": 0.0,
                    "standard_table_mutations": 0,
                    "select_star_count": 0,
                    "unreleased_api_count": 0,
                    "missing_auth_checks": 0,
                    "dynamic_sql_risk": 0,
                    "lines_of_code": 10,
                },
            },
        )
    except Exception:
        # Non-fatal: individual tool calls will still run and retry on demand
        pass


async def stop_warm_mcp_pool() -> None:
    """Gracefully shut down the persistent FastMCP stdio subprocess."""
    global _WARM_WORKER, _WARM_POOL_ENABLED
    _WARM_POOL_ENABLED = False
    worker = _WARM_WORKER
    _WARM_WORKER = None
    if worker is not None:
        await worker.stop()


@asynccontextmanager
async def open_mcp_session() -> AsyncIterator[CoreGuardMcpSession | _PooledMcpSession]:
    """Yield the warm persistent MCP ClientSession when active, or spawn a fresh stdio session."""
    global _WARM_WORKER
    if _WARM_POOL_ENABLED and _WARM_WORKER is not None:
        loop = asyncio.get_running_loop()
        if _WARM_WORKER._loop is None or _WARM_WORKER._loop is loop:
            await _WARM_WORKER.start()
            yield _PooledMcpSession(_WARM_WORKER)
            return

    params, _ = _build_server_params()
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            yield CoreGuardMcpSession(session)


async def discover_mcp_tools() -> tuple[list[dict[str, Any]], float]:
    async with open_mcp_session() as client:
        return await client.list_tools()


async def invoke_mcp_tool(name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], float]:
    async with open_mcp_session() as client:
        return await client.call_tool(name, arguments)
