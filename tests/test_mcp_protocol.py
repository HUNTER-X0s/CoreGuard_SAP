from __future__ import annotations

import pytest

from backend.app.engines.audit_ledger import get_audit_ledger
from mcp_server.client import open_mcp_session


@pytest.mark.asyncio
async def test_mcp_stdio_discovery_and_all_five_tools() -> None:
    expected_tools = {
        "scan_legacy_abap_sql",
        "triage_basis_system_logs",
        "predict_migration_and_risk_ml",
        "search_clean_core_rag",
        "stage_governed_transport",
    }

    async with open_mcp_session() as mcp:
        tools, latency_ms = await mcp.list_tools()
        assert latency_ms >= 0.0
        discovered_names = {t["name"] for t in tools}
        assert expected_tools == discovered_names

        # 1. scan_legacy_abap_sql
        scan_out, _ = await mcp.call_tool(
            "scan_legacy_abap_sql",
            {"abap_code": "SELECT * FROM konv INTO TABLE lt_konv."},
        )
        assert scan_out["clean_core_level"] in {"C", "D"}
        assert "KONV" in scan_out["detected_tables"]

        # 2. triage_basis_system_logs
        basis_out, _ = await mcp.call_tool(
            "triage_basis_system_logs",
            {"logs": "ST22 TSV_TNEW_PAGE_ALLOC_FAILED Program ZMM_TEST SM21 R68"},
        )
        assert basis_out["incident_detected"] is True
        assert basis_out["primary_dump"] == "TSV_TNEW_PAGE_ALLOC_FAILED"

        # 3. predict_migration_and_risk_ml
        ml_out, _ = await mcp.call_tool(
            "predict_migration_and_risk_ml",
            {
                "nested_loop_depth": 2,
                "obsolete_table_density": 14.0,
                "standard_table_mutations": 1,
                "select_star_count": 2,
                "unreleased_api_count": 2,
                "missing_auth_checks": 1,
                "dynamic_sql_risk": 0,
                "lines_of_code": 250,
                "error_burst_rate": 12.0,
                "memory_ratio": 0.9,
                "lock_wait_events": 4,
                "rfc_timeout_count": 2,
            },
        )
        assert ml_out["risk_tier"] in {"MEDIUM", "HIGH", "CRITICAL"}
        assert ml_out["predicted_remediation_hours"] > 0

        # 4. search_clean_core_rag
        rag_out, _ = await mcp.call_tool(
            "search_clean_core_rag",
            {"query": "KONV PRCD_ELEMENTS", "top_k": 2},
        )
        assert len(rag_out["hits"]) == 2

        # 5. stage_governed_transport (must refuse unapproved call, succeed with pending token)
        denied_out, _ = await mcp.call_tool(
            "stage_governed_transport",
            {
                "approval_token": "HITL-UNAPPROVED",
                "approved_by": "test-bot",
                "human_approved": False,
            },
        )
        assert denied_out["status"] == "DENIED"

        ledger = get_audit_ledger()
        token = ledger.issue_pending_token(
            run_id="RUN-MCP-TEST",
            scenario_title="MCP Integration",
            artifact_type="abap_sql",
            risk_tier="HIGH",
            confidence_score=0.9,
            clean_core_before=30,
            clean_core_after=96,
            hours_saved=10.0,
            modernized_code="CLASS zcl_ok DEFINITION. ENDCLASS.",
        )
        staged_out, _ = await mcp.call_tool(
            "stage_governed_transport",
            {
                "approval_token": token,
                "approved_by": "MCP Test Reviewer",
                "target_package": "ZCLEAN_CORE_MOD",
                "human_approved": True,
                "decision": "APPROVE",
            },
        )
        assert staged_out["status"] == "STAGED"
        assert staged_out["transport_id"] == "SAPK900001"
