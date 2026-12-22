from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

RiskTier = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
CleanCoreLevel = Literal["A", "B", "C", "D"]
SeverityLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class FindingItem(BaseModel):
    rule_id: str
    category: str
    severity: SeverityLevel
    clean_core_level_impact: CleanCoreLevel
    line_number: int
    code_snippet: str
    title: str
    remediation: str
    sap_note: str | None = None
    target_api: str | None = None


class AbapScanFeatures(BaseModel):
    nested_loop_depth: int = 0
    obsolete_table_density: float = 0.0
    standard_table_mutations: int = 0
    select_star_count: int = 0
    unreleased_api_count: int = 0
    missing_auth_checks: int = 0
    dynamic_sql_risk: int = 0
    lines_of_code: int = 0
    obsolete_table_hits: int = 0


class AbapScanResult(BaseModel):
    clean_core_score: int = Field(ge=0, le=100)
    clean_core_level: CleanCoreLevel
    findings_count: int
    findings: list[FindingItem]
    features: AbapScanFeatures
    detected_tables: list[str]
    released_apis_used: list[str]
    injection_warning: bool = False
    summary: str


class BasisRootCauseStep(BaseModel):
    stage: str
    source: Literal["ST22", "SM21", "DEV_W", "SM12"]
    signature: str
    explanation: str
    sap_note: str | None = None


class BasisTelemetryFeatures(BaseModel):
    error_burst_rate: float = 0.0
    memory_ratio: float = 0.0
    lock_wait_events: int = 0
    rfc_timeout_count: int = 0


class BasisTriageResult(BaseModel):
    incident_detected: bool
    primary_dump: str | None = None
    culprit_program: str | None = None
    culprit_user: str | None = None
    affected_tables: list[str]
    sm21_codes: list[str]
    root_cause_chain: list[BasisRootCauseStep]
    basis_mitigations: list[str]
    abap_permanent_fixes: list[str]
    telemetry: BasisTelemetryFeatures
    severity: SeverityLevel
    summary: str


class MLFeatureVector(BaseModel):
    nested_loop_depth: int = Field(ge=0, le=10)
    obsolete_table_density: float = Field(ge=0.0, le=100.0)
    standard_table_mutations: int = Field(ge=0, le=100)
    select_star_count: int = Field(ge=0, le=100)
    unreleased_api_count: int = Field(ge=0, le=100)
    missing_auth_checks: int = Field(ge=0, le=20)
    dynamic_sql_risk: int = Field(ge=0, le=20)
    lines_of_code: int = Field(ge=1, le=50000)
    error_burst_rate: float = Field(ge=0.0, le=500.0)
    memory_ratio: float = Field(ge=0.0, le=5.0)
    lock_wait_events: int = Field(ge=0, le=500)
    rfc_timeout_count: int = Field(ge=0, le=500)


class FeatureAttribution(BaseModel):
    feature: str
    label: str
    value: float
    importance: float
    contribution_score: float


class MLPredictionResult(BaseModel):
    risk_tier: RiskTier
    risk_probabilities: dict[str, float]
    predicted_remediation_hours: float
    estimated_hours_saved: float
    confidence_score: float
    feature_attributions: list[FeatureAttribution]
    model_version: str
    holdout_metrics: dict[str, Any]


class RagDocumentHit(BaseModel):
    doc_id: str
    title: str
    category: str
    sap_note: str
    clean_core_level: str
    target_api: str
    snippet: str
    similarity_score: float


class TransportStageRequest(BaseModel):
    approval_token: str = Field(..., min_length=8, max_length=128)
    approved_by: str = Field(..., min_length=2, max_length=80)
    target_package: str = Field(default="ZCLEAN_CORE_MOD", min_length=2, max_length=40)
    human_approved: bool = False
    decision: Literal["APPROVE", "REJECT"] = "APPROVE"
    notes: str = Field(default="", max_length=500)


class TransportStageResponse(BaseModel):
    status: Literal["STAGED", "REJECTED", "DENIED"]
    transport_id: str | None = None
    decision: str
    approved_by: str
    modernized_code_sha256: str | None = None
    entry_hash: str | None = None
    message: str
    created_at: str


class LedgerEntry(BaseModel):
    id: int
    transport_id: str
    run_id: str
    approval_token: str
    approved_by: str
    decision: str
    scenario_title: str
    risk_tier: str
    clean_core_before: int
    clean_core_after: int
    hours_saved: float
    target_package: str
    modernized_code_sha256: str
    prev_hash: str
    entry_hash: str
    notes: str
    created_at: str


class LedgerVerificationResult(BaseModel):
    valid: bool
    total_entries: int
    broken_at_id: int | None = None
    head_hash: str = ""
    checked_at: str = ""
    message: str


class AnalyzeRequest(BaseModel):
    scenario_id: str = Field(default="custom", max_length=64)
    scenario_title: str = Field(default="Custom SAP Artifact Analysis", max_length=160)
    artifact_type: Literal["abap_sql", "basis_log", "hybrid"] = "hybrid"
    abap_code: str = Field(default="", max_length=100_000)
    basis_logs: str = Field(default="", max_length=100_000)
    target_package: str = Field(default="ZCLEAN_CORE_MOD", max_length=40)


class PresetScenario(BaseModel):
    id: str
    title: str
    badge: str
    artifact_type: Literal["abap_sql", "basis_log", "hybrid"]
    summary: str
    abap_code: str
    basis_logs: str
