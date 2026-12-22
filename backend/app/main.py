from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.config import get_settings
from backend.app.engines.audit_ledger import get_audit_ledger
from backend.app.engines.ml_predictor import get_ml_bundle
from backend.app.engines.rag_store import get_rag_store
from mcp_server.client import start_warm_mcp_pool, stop_warm_mcp_pool


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    settings.ensure_directories()
    get_ml_bundle()
    get_rag_store()
    get_audit_ledger()
    from backend.app.engines.auth import get_auth_store

    get_auth_store()
    await start_warm_mcp_pool()
    try:
        yield
    finally:
        await stop_warm_mcp_pool()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="CoreGuard SAP — S/4HANA Clean Core Assessment, Basis Operations & Change Governance",
        lifespan=lifespan,
    )

    allowed_origins = [
        "http://localhost:3002",
        "http://127.0.0.1:3002",
        settings.coreguard_frontend_url,
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(dict.fromkeys(allowed_origins)),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    app.include_router(router)
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    cfg = get_settings()
    uvicorn.run(
        "backend.app.main:app",
        host=cfg.coreguard_host,
        port=cfg.coreguard_backend_port,
        reload=False,
    )
