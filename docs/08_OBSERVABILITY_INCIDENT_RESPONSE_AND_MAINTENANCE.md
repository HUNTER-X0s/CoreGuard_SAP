# Phase 7 — Observability, Incident Response & Maintenance: CoreGuard SAP

**Document ID:** CG-SDLC-08  
**Version:** 1.0.0  

---

## 1. Observability & Telemetry Architecture

Every analysis request receives a UUID `run_id` propagated across FastAPI SSE events, MCP tool calls, ML predictions, and SQLite audit rows.

### Live Metrics Exposed (`GET /api/v1/metrics`)
- `total_analyses`: Total runs executed since startup + persisted ledger count.
- `avg_clean_core_gain`: Mean Before -> After Clean Core Score improvement.
- `avg_confidence_score`: Running mean composite confidence across runs.
- `confidence_gate_holds`: Count of runs gated below `0.75` requiring Senior Architect review.
- `hitl_approvals` / `hitl_rejections`: Governance decision breakdown.
- `mcp_tool_calls`: Per-tool execution counts and average latencies (`ms`).
- `active_llm_provider`: Live provider selected (`groq`, `gemini`, `ollama`, or `deterministic_synthesizer`).

Structured JSON logs are written to `backend/logs/coreguard.jsonl` (never containing API keys or PII).

---

## 2. Incident Response Playbooks

| Incident ID | Symptom | Severity | Automated Protection | Operator Remediation |
|---|---|---|---|---|
| **IR-01** | Cloud LLM API timeout / 429 rate-limit / missing key | **SEV-3** | Orchestrator automatically falls back to local Ollama `llama3` or Deterministic Grounded Synthesizer within `2s` | Check provider badge in UI header; supply valid key in `.env` or keep local Ollama active |
| **IR-02** | MCP `stdio_client` subprocess error | **SEV-2** | SSE emits structured `error` event and closes stream cleanly; HITL staging stays locked | Inspect `backend/logs/coreguard.jsonl`; run `python -m pytest tests/test_mcp_protocol.py` |
| **IR-03** | SQLite SHA-256 chain verification fails (`GET /api/v1/ledger/verify` returns `valid: false`) | **SEV-1** | UI surfaces prominent red **INTEGRITY ALERT** banner and locks staging | Quarantine `backend/data/coreguard_audit.db`, inspect `broken_at_id`, restore verified snapshot |
| **IR-04** | ML Risk Model drift or unexpected confidence drop (`< 0.65` across presets) | **SEV-2** | Confidence Gate automatically holds runs for Senior Architect review | Re-run `python ml/train_models.py` with updated labeled Z-program telemetry and verify holdout F1 |
| **IR-05** | Suspected Prompt Injection inside ABAP/log input | **SEV-2** | Input shield strips control markers; `stage_governed_transport` cannot run without interactive UI token | Review rejected payload in audit logs; add adversarial pattern to `tests/test_hitl_and_ledger.py` |

---

## 3. Continuous Feedback & Maintenance Loop

1. **Architect Feedback Capture:** Every HITL `Approve` or `Reject` action captures operator notes and final Clean Core verification score in `transport_ledger`.
2. **Knowledge Base Refresh:** New SAP Simplification Notes and C1-released APIs can be appended to `backend/app/engines/rag_knowledge_seed.py` and re-indexed in ChromaDB automatically on startup/refresh.
3. **Scheduled ML Retraining:** Export reviewed runs + remediation actuals into `ml/data/sap_migration_corpus.csv` and execute `python ml/train_models.py` to regenerate versioned `.joblib` artifacts and `metrics.json`.
