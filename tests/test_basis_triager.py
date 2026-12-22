from __future__ import annotations

from backend.app.engines.basis_triager import triage_basis_system_logs
from backend.app.presets import PRESET_SCENARIOS


def test_triage_cascading_basis_outage_logs() -> None:
    preset = next(p for p in PRESET_SCENARIOS if p.id == "basis_crash_cascade")
    res = triage_basis_system_logs(preset.basis_logs)
    assert res.incident_detected is True
    assert res.severity == "CRITICAL"
    assert res.primary_dump == "TSV_TNEW_PAGE_ALLOC_FAILED"
    assert res.culprit_program == "ZMM_STOCK_SYNC"
    assert res.culprit_user == "RFC_BATCH_MM"
    assert "MSEG" in res.affected_tables
    assert {"R68", "BY4", "AB0", "EA1", "F3T"}.issubset(set(res.sm21_codes))
    assert res.telemetry.memory_ratio >= 0.95
    assert res.telemetry.lock_wait_events >= 1
    assert res.telemetry.rfc_timeout_count >= 1
    assert len(res.basis_mitigations) >= 2
    assert len(res.abap_permanent_fixes) >= 2


def test_empty_basis_logs_baseline() -> None:
    res = triage_basis_system_logs("")
    assert res.incident_detected is False
    assert res.severity == "LOW"
    assert res.root_cause_chain == []
