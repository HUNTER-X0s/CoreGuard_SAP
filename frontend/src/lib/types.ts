export type RiskTier = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type CleanCoreLevel = "A" | "B" | "C" | "D";
export type ArtifactType = "abap_sql" | "basis_log" | "hybrid";

export interface AuthenticatedUser {
  id: number;
  email: string;
  full_name: string;
  role: string;
  department: string;
  initials: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_at: string;
  user: AuthenticatedUser;
}

export interface PresetScenario {
  id: string;
  title: string;
  badge: string;
  artifact_type: ArtifactType;
  summary: string;
  abap_code: string;
  basis_logs: string;
}

export interface FindingItem {
  rule_id: string;
  category: string;
  severity: RiskTier;
  clean_core_level_impact: CleanCoreLevel;
  line_number: number;
  code_snippet: string;
  title: string;
  remediation: string;
  sap_note?: string | null;
  target_api?: string | null;
}

export interface BasisRootCauseStep {
  stage: string;
  source: "ST22" | "SM21" | "DEV_W" | "SM12";
  signature: string;
  explanation: string;
  sap_note?: string | null;
}

export interface BasisTelemetryFeatures {
  error_burst_rate: number;
  memory_ratio: number;
  lock_wait_events: number;
  rfc_timeout_count: number;
}

export interface BasisTriageResult {
  incident_detected: boolean;
  primary_dump?: string | null;
  culprit_program?: string | null;
  culprit_user?: string | null;
  affected_tables: string[];
  sm21_codes: string[];
  root_cause_chain: BasisRootCauseStep[];
  basis_mitigations: string[];
  abap_permanent_fixes: string[];
  telemetry: BasisTelemetryFeatures;
  severity: RiskTier;
  summary: string;
}

export interface FeatureAttribution {
  feature: string;
  label: string;
  value: number;
  importance: number;
  contribution_score: number;
}

export interface MLPredictionResult {
  risk_tier: RiskTier;
  risk_probabilities: Record<string, number>;
  predicted_remediation_hours: number;
  estimated_hours_saved: number;
  confidence_score: number;
  feature_attributions: FeatureAttribution[];
  model_version: string;
  holdout_metrics: Record<string, number | string | null>;
}

export interface RagDocumentHit {
  doc_id: string;
  title: string;
  category: string;
  sap_note: string;
  clean_core_level: string;
  target_api: string;
  snippet: string;
  similarity_score: number;
}

export interface GuidanceDoc {
  id: string;
  title: string;
  category: string;
  sap_note: string;
  clean_core_level: string;
  target_api: string;
  content: string;
}

export interface DiffPayload {
  run_id: string;
  legacy_code: string;
  modernized_code: string;
  clean_core_before: number;
  clean_core_level_before: CleanCoreLevel;
  clean_core_after: number;
  clean_core_level_after: CleanCoreLevel;
  rationale: string;
  key_changes: string[];
  findings: FindingItem[];
  basis_triage?: BasisTriageResult | null;
  rag_hits: RagDocumentHit[];
  provider_used: string;
}

export interface ApprovalGatePayload {
  run_id: string;
  approval_token: string;
  confidence_score: number;
  threshold: number;
  gate_status: string;
  requires_senior_review: boolean;
  injection_warning: boolean;
  target_package: string;
  message: string;
}

export interface ActivityEventItem {
  id: string;
  kind: "start" | "scan" | "risk" | "check" | "approval" | "done" | "error";
  label: string;
  title: string;
  detail: string;
  durationMs?: number;
  timestamp: string;
}

export interface TransportStageResponse {
  status: "STAGED" | "REJECTED" | "DENIED";
  transport_id?: string | null;
  decision: string;
  approved_by: string;
  modernized_code_sha256?: string | null;
  entry_hash?: string | null;
  message: string;
  created_at: string;
}

export interface LedgerEntry {
  id: number;
  transport_id: string;
  run_id: string;
  approval_token: string;
  approved_by: string;
  decision: string;
  scenario_title: string;
  risk_tier: string;
  clean_core_before: number;
  clean_core_after: number;
  hours_saved: number;
  target_package: string;
  modernized_code_sha256: string;
  prev_hash: string;
  entry_hash: string;
  notes: string;
  created_at: string;
}

export interface LedgerVerificationResult {
  valid: boolean;
  total_entries: number;
  broken_at_id?: number | null;
  head_hash?: string;
  checked_at?: string;
  message: string;
}

export interface HealthStatus {
  status: string;
  app: string;
  version: string;
  ml_models_loaded: boolean;
  ledger_integrity_ok: boolean;
  ledger_entries: number;
}
