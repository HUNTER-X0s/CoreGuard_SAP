from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Ensure repository root is importable when launched as a subprocess via stdio
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from mcp.server.fastmcp import FastMCP  # noqa: E402

from backend.app.engines.abap_scanner import scan_legacy_abap_sql as run_abap_scan  # noqa: E402
from backend.app.engines.audit_ledger import get_audit_ledger  # noqa: E402
from backend.app.engines.basis_triager import triage_basis_system_logs as run_basis_triage  # noqa: E402
from backend.app.engines.ml_predictor import predict_migration_and_risk  # noqa: E402
from backend.app.engines.rag_store import get_rag_store  # noqa: E402
from backend.app.schemas import MLFeatureVector  # noqa: E402

mcp = FastMCP("CoreGuard-SAP-MCP")


@mcp.tool()
def scan_legacy_abap_sql(abap_code: str) -> str:
    """Deterministic AST/pattern scanner detecting S/4HANA Clean Core violations (KONV, BSEG, VBUK, BSIS, LIKP, direct writes, SELECT *, nested SELECT-in-LOOP, unreleased APIs)."""
    result = run_abap_scan(abap_code)
    return json.dumps(result.model_dump(), indent=2)


@mcp.tool()
def triage_basis_system_logs(logs: str) -> str:
    """Parses SAP Basis ST22 short dumps, SM21 system logs, SM12/ENQHISOVR enqueue overflows, and dev_w* developer traces for root-cause chains."""
    result = run_basis_triage(logs)
    return json.dumps(result.model_dump(), indent=2)


@mcp.tool()
def predict_migration_and_risk_ml(
    nested_loop_depth: int,
    obsolete_table_density: float,
    standard_table_mutations: int,
    select_star_count: int,
    unreleased_api_count: int,
    missing_auth_checks: int,
    dynamic_sql_risk: int,
    lines_of_code: int,
    error_burst_rate: float = 0.0,
    memory_ratio: float = 0.25,
    lock_wait_events: int = 0,
    rfc_timeout_count: int = 0,
) -> str:
    """Runs trained LightGBM Risk Classifier & Effort Regressor on 12 static-code & Basis telemetry features."""
    vector = MLFeatureVector(
        nested_loop_depth=nested_loop_depth,
        obsolete_table_density=obsolete_table_density,
        standard_table_mutations=standard_table_mutations,
        select_star_count=select_star_count,
        unreleased_api_count=unreleased_api_count,
        missing_auth_checks=missing_auth_checks,
        dynamic_sql_risk=dynamic_sql_risk,
        lines_of_code=max(1, lines_of_code),
        error_burst_rate=error_burst_rate,
        memory_ratio=memory_ratio,
        lock_wait_events=lock_wait_events,
        rfc_timeout_count=rfc_timeout_count,
    )
    prediction = predict_migration_and_risk(vector)
    return json.dumps(prediction.model_dump(), indent=2)


@mcp.tool()
def search_clean_core_rag(query: str, top_k: int = 4) -> str:
    """ChromaDB semantic vector search over SAP S/4HANA Simplification Items, C1-released APIs, ABAP Cloud patterns, and Basis runbooks."""
    store = get_rag_store()
    hits = store.search(query=query, top_k=top_k)
    payload: dict[str, Any] = {
        "query": query,
        "collection_count": store.count(),
        "hits": [h.model_dump() for h in hits],
    }
    return json.dumps(payload, indent=2)


@mcp.tool()
def stage_governed_transport(
    approval_token: str,
    approved_by: str,
    target_package: str = "ZCLEAN_CORE_MOD",
    human_approved: bool = False,
    decision: str = "APPROVE",
    notes: str = "",
) -> str:
    """Write tool strictly gated behind Human-in-the-Loop approval; persists governed transport & SHA-256 audit hash to SQLite."""
    ledger = get_audit_ledger()
    resp = ledger.stage_governed_transport(
        approval_token=approval_token,
        approved_by=approved_by,
        target_package=target_package,
        human_approved=human_approved,
        decision=decision,
        notes=notes,
    )
    return json.dumps(resp.model_dump(), indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
