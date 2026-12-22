from __future__ import annotations

import sqlite3
from pathlib import Path

from backend.app.engines.audit_ledger import AuditLedger


def test_hitl_gate_blocks_unapproved_and_forged_tokens(tmp_path: Path) -> None:
    ledger = AuditLedger(tmp_path / "audit.db")
    token = ledger.issue_pending_token(
        run_id="RUN-TEST-01",
        scenario_title="SD Pricing",
        artifact_type="abap_sql",
        risk_tier="HIGH",
        confidence_score=0.92,
        clean_core_before=24,
        clean_core_after=96,
        hours_saved=14.2,
        modernized_code="CLASS zcl_clean DEFINITION. ENDCLASS.",
    )

    # Attempt autonomous staging without human_approved=True
    denied = ledger.stage_governed_transport(
        approval_token=token,
        approved_by="autonomous-agent",
        target_package="ZCLEAN_CORE_MOD",
        human_approved=False,
        decision="APPROVE",
    )
    assert denied.status == "DENIED"
    assert denied.decision == "PERMISSION_DENIED_HITL_REQUIRED"
    assert ledger.list_entries() == []

    # Forged token must fail
    forged = ledger.stage_governed_transport(
        approval_token="HITL-FORGED-9999",
        approved_by="attacker",
        target_package="ZCLEAN_CORE_MOD",
        human_approved=True,
        decision="APPROVE",
    )
    assert forged.status == "DENIED"
    assert forged.decision == "INVALID_APPROVAL_TOKEN"


def test_sha256_chain_persists_and_detects_sqlite_tampering(tmp_path: Path) -> None:
    db_file = tmp_path / "audit.db"
    ledger = AuditLedger(db_file)

    tok1 = ledger.issue_pending_token(
        run_id="RUN-1",
        scenario_title="SD Pricing",
        artifact_type="abap_sql",
        risk_tier="HIGH",
        confidence_score=0.91,
        clean_core_before=22,
        clean_core_after=96,
        hours_saved=12.5,
        modernized_code="CLASS zcl_1 DEFINITION. ENDCLASS.",
    )
    res1 = ledger.stage_governed_transport(
        approval_token=tok1,
        approved_by="Lead Architect",
        target_package="ZCLEAN_CORE_MOD",
        human_approved=True,
        decision="APPROVE",
        notes="Approved in QA",
    )
    assert res1.status == "STAGED"
    assert res1.transport_id == "SAPK900001"

    # Reusing same token must be denied
    replay = ledger.stage_governed_transport(
        approval_token=tok1,
        approved_by="Lead Architect",
        target_package="ZCLEAN_CORE_MOD",
        human_approved=True,
        decision="APPROVE",
    )
    assert replay.status == "DENIED"
    assert replay.decision == "TOKEN_ALREADY_CONSUMED"

    # Integrity verification passes before tampering
    ok = ledger.verify_chain()
    assert ok.valid is True
    assert ok.total_entries == 1

    # Tamper directly with SQLite row without recomputing SHA-256 chain
    with sqlite3.connect(str(db_file)) as conn:
        conn.execute("UPDATE transport_ledger SET hours_saved = 999.0 WHERE id = 1")
        conn.commit()

    tampered = ledger.verify_chain()
    assert tampered.valid is False
    assert tampered.broken_at_id == 1
