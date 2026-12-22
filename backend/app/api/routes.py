from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import StreamingResponse

from backend.app.agent.orchestrator import OBSERVABILITY, run_confidence_gated_agent
from backend.app.config import get_settings
from backend.app.engines.audit_ledger import get_audit_ledger
from backend.app.engines.auth import (
    AuthenticatedUser,
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    get_auth_store,
)
from backend.app.engines.ml_predictor import get_ml_bundle
from backend.app.engines.rag_knowledge_seed import SAP_KNOWLEDGE_DOCS
from backend.app.engines.rag_store import get_rag_store
from backend.app.presets import PRESET_SCENARIOS
from backend.app.schemas import (
    AnalyzeRequest,
    LedgerEntry,
    LedgerVerificationResult,
    PresetScenario,
    TransportStageRequest,
    TransportStageResponse,
)
from mcp_server.client import discover_mcp_tools, invoke_mcp_tool

router = APIRouter(prefix="/api/v1", tags=["coreguard"])
logger = logging.getLogger("coreguard")


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def require_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    token = _extract_bearer(authorization)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")
    user = get_auth_store().get_user_by_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid. Please sign in again.")
    return user


def _write_audit_log(event: str, detail: dict[str, Any]) -> None:
    settings = get_settings()
    settings.ensure_directories()
    record = {
        "timestamp": datetime.now(UTC).isoformat(),
        "event": event,
        **detail,
    }
    try:
        with settings.log_file_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError:
        logger.warning("Failed writing JSONL audit log")


@router.post("/auth/login", response_model=AuthResponse)
async def login(req: LoginRequest) -> AuthResponse:
    session = get_auth_store().authenticate(req.email, req.password)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    _write_audit_log("user_login", {"user_email": session.user.email, "role": session.user.role})
    return session


@router.post("/auth/register", response_model=AuthResponse)
async def register(req: RegisterRequest) -> AuthResponse:
    session = get_auth_store().register(req)
    if not session:
        raise HTTPException(
            status_code=409,
            detail="Account already exists or email address is invalid.",
        )
    _write_audit_log("user_registered", {"user_email": session.user.email, "role": session.user.role})
    return session


@router.get("/auth/me", response_model=AuthenticatedUser)
async def get_me(user: AuthenticatedUser = Depends(require_user)) -> AuthenticatedUser:
    return user


@router.post("/auth/logout")
async def logout(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    token = _extract_bearer(authorization)
    revoked = get_auth_store().revoke_token(token) if token else False
    return {"revoked": revoked}


@router.get("/health")
async def health_check() -> dict[str, Any]:
    settings = get_settings()
    ml_bundle = get_ml_bundle()
    rag = get_rag_store()
    ledger = get_audit_ledger()
    chain = ledger.verify_chain()
    return {
        "status": "healthy" if chain.valid else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "ml_models_loaded": True,
        "ml_model_version": ml_bundle.metrics.get("model_version"),
        "ml_holdout_accuracy": ml_bundle.metrics.get("accuracy"),
        "rag_documents_indexed": rag.count(),
        "ledger_integrity_ok": chain.valid,
        "ledger_entries": chain.total_entries,
    }


@router.get("/metrics")
async def get_metrics(user: AuthenticatedUser = Depends(require_user)) -> dict[str, Any]:
    _ = user
    ledger = get_audit_ledger()
    snap = OBSERVABILITY.snapshot()
    snap["persisted_ledger_entries"] = len(ledger.list_entries(limit=200))
    return snap


@router.get("/presets", response_model=list[PresetScenario])
async def list_presets(user: AuthenticatedUser = Depends(require_user)) -> list[PresetScenario]:
    _ = user
    return PRESET_SCENARIOS


@router.get("/guidance")
async def list_guidance(user: AuthenticatedUser = Depends(require_user)) -> list[dict[str, str]]:
    _ = user
    return SAP_KNOWLEDGE_DOCS


@router.get("/mcp/tools")
async def list_mcp_tools() -> dict[str, Any]:
    tools, latency_ms = await discover_mcp_tools()
    return {
        "protocol": "Model Context Protocol (FastMCP / stdio)",
        "tool_count": len(tools),
        "discovery_latency_ms": latency_ms,
        "tools": tools,
    }


@router.post("/analyze/stream")
async def analyze_stream(
    req: AnalyzeRequest,
    user: AuthenticatedUser = Depends(require_user),
) -> StreamingResponse:
    if not req.abap_code.strip() and not req.basis_logs.strip():
        raise HTTPException(
            status_code=422,
            detail="Provide either ABAP/SQL source code or SAP Basis logs to assess.",
        )
    _write_audit_log(
        "assessment_started",
        {
            "scenario_id": req.scenario_id,
            "artifact_type": req.artifact_type,
            "requested_by": user.email,
        },
    )

    async def _sse_bytes() -> Any:
        async for evt in run_confidence_gated_agent(req):
            event_name = evt.get("event", "message")
            data_str = evt.get("data", "{}")
            yield f"event: {event_name}\ndata: {data_str}\n\n"

    return StreamingResponse(
        _sse_bytes(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/transports/approve", response_model=TransportStageResponse)
async def approve_or_reject_transport(
    req: TransportStageRequest,
    user: AuthenticatedUser = Depends(require_user),
) -> TransportStageResponse:
    # Bind approver identity strictly to the authenticated session user
    verified_approver = f"{user.full_name} ({user.role})"
    raw, latency_ms = await invoke_mcp_tool(
        "stage_governed_transport",
        {
            "approval_token": req.approval_token,
            "approved_by": verified_approver,
            "target_package": req.target_package,
            "human_approved": req.human_approved,
            "decision": req.decision,
            "notes": req.notes,
        },
    )
    OBSERVABILITY.record_tool_latency("stage_governed_transport", latency_ms)
    resp = TransportStageResponse(**raw)

    _write_audit_log(
        "transport_gate_decision",
        {
            "status": resp.status,
            "decision": resp.decision,
            "transport_id": resp.transport_id,
            "approved_by": verified_approver,
            "user_email": user.email,
            "latency_ms": latency_ms,
        },
    )

    if resp.status == "DENIED":
        raise HTTPException(status_code=403, detail=resp.model_dump())

    if resp.status == "STAGED":
        OBSERVABILITY.hitl_approvals += 1
    elif resp.status == "REJECTED":
        OBSERVABILITY.hitl_rejections += 1

    return resp


@router.get("/ledger", response_model=list[LedgerEntry])
async def get_ledger(
    limit: int = Query(default=50, ge=1, le=200),
    user: AuthenticatedUser = Depends(require_user),
) -> list[LedgerEntry]:
    _ = user
    ledger = get_audit_ledger()
    return ledger.list_entries(limit=limit)


@router.get("/ledger/verify", response_model=LedgerVerificationResult)
async def verify_ledger(user: AuthenticatedUser = Depends(require_user)) -> LedgerVerificationResult:
    _ = user
    ledger = get_audit_ledger()
    return ledger.verify_chain()
