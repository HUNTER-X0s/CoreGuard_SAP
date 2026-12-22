# Phase 3a — System Architecture & Engineering Design: CoreGuard SAP

**Document ID:** CG-SDLC-03  
**Version:** 1.0.0  

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    subgraph UI["Frontend Command Center (Next.js 14 + Tailwind · :3002)"]
        ROI["Executive ROI Bar"]
        WB["Workbench: Presets / Custom Editor / Diff Viewer"]
        MLChart["ML Feature Attribution & Risk Gate"]
        HITL["HITL Gate: Approve & Stage Transport"]
        Ledger["SQLite SHA-256 Audit Ledger"]
        Trace["Live MCP & ReAct Execution Trace"]
    end

    subgraph API["FastAPI Orchestrator & Confidence-Gated Agent (:8002)"]
        SSE["POST /api/v1/analyze/stream (SSE)"]
        Approve["POST /api/v1/transports/approve"]
        Agent["Confidence-Gated ReAct Agent"]
        LLM["LLM Cascade: Groq -> Gemini -> Ollama llama3 -> Synthesizer"]
    end

    subgraph MCP["Real MCP Layer (mcp Python SDK · stdio_client <-> FastMCP)"]
        Client["ClientSession (list_tools / call_tool)"]
        Server["FastMCP Server (5 Structured Tools)"]
        T1["scan_legacy_abap_sql"]
        T2["triage_basis_system_logs"]
        T3["predict_migration_and_risk_ml"]
        T4["search_clean_core_rag"]
        T5["stage_governed_transport (HITL Gated)"]
    end

    subgraph Data["Models, Vector Store & Persistence"]
        ML["LightGBM / Scikit-Learn (.joblib)"]
        Chroma["ChromaDB Vector Store"]
        SQLite["SQLite Chained SHA-256 Ledger"]
    end

    UI <-->|HTTP JSON / SSE| API
    Agent --> LLM
    Agent --> Client
    Client <-->|JSON-RPC over stdio| Server
    Server --> T1 & T2 & T3 & T4 & T5
    T3 --> ML
    T4 --> Chroma
    T5 --> SQLite
    Approve --> Client
```

---

## 2. Confidence-Gated Agent State Machine

```mermaid
stateDiagram-v2
    [*] --> InputValidation: Receive ABAP/SQL or Basis Log
    InputValidation --> MCPDiscovery: Spawn/Connect stdio ClientSession -> list_tools()
    MCPDiscovery --> DeterministicScan: call_tool(scan_legacy_abap_sql / triage_basis_system_logs)
    DeterministicScan --> MLRiskInference: call_tool(predict_migration_and_risk_ml)
    MLRiskInference --> RAGRetrieval: call_tool(search_clean_core_rag)
    RAGRetrieval --> DraftRemediation: LLM / Synthesizer drafts Clean-Core fix + Runbook
    DraftRemediation --> VerificationPass: Re-scan modernized code via scan_legacy_abap_sql
    VerificationPass --> ConfidenceGate: Evaluate composite confidence vs 0.75 threshold
    ConfidenceGate --> AwaitingHumanApproval: Emit pending approval_token + diff + ROI metrics
    AwaitingHumanApproval --> TransportStaged: Human clicks Approve -> call_tool(stage_governed_transport)
    AwaitingHumanApproval --> ArchitectRejected: Human clicks Reject -> Record rejection in SQLite
    TransportStaged --> [*]
    ArchitectRejected --> [*]
```

---

## 3. Repository Structure

```text
z:\SAP\
├── docs/                                # 7-Phase SDLC documentation suite
├── ml/
│   ├── data/                            # Generated & curated training corpus CSV
│   ├── artifacts/                       # Trained risk_model.joblib, effort_model.joblib, metrics.json
│   └── train_models.py                  # Reproducible LightGBM / Sklearn training & validation
├── mcp_server/
│   ├── __init__.py
│   ├── server.py                        # FastMCP server exposing all 5 MCP tools
│   └── client.py                        # Official mcp stdio_client / ClientSession wrapper
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI entry point (:8002)
│   │   ├── config.py                    # Typed settings & provider cascade configuration
│   │   ├── schemas.py                   # Pydantic v2 contracts
│   │   ├── presets.py                   # 4 real-world SAP ECC & Basis scenarios
│   │   ├── engines/
│   │   │   ├── abap_scanner.py          # Deterministic ABAP/SQL Clean Core scanner
│   │   │   ├── basis_triager.py         # SAP ST22/SM21/dev_w* triager
│   │   │   ├── ml_predictor.py          # LightGBM/Sklearn feature extraction & inference
│   │   │   ├── rag_store.py             # ChromaDB SAP knowledge base & search
│   │   │   └── audit_ledger.py          # SQLite HITL gating & SHA-256 hash chain
│   │   ├── agent/
│   │   │   ├── llm_provider.py          # Groq -> Gemini -> Ollama -> Deterministic fallback
│   │   │   └── orchestrator.py          # Confidence-gated ReAct SSE generator
│   │   └── api/
│   │       └── routes.py                # REST & SSE endpoints
│   └── data/                            # Runtime SQLite & ChromaDB storage
├── frontend/                            # Next.js 14 (App Router, TS, Tailwind · :3002)
├── tests/                               # Pytest suite (Unit, ML, MCP, API, HITL Security)
├── .github/workflows/ci.yml             # DevSecOps CI pipeline
├── docker-compose.yml                   # Containerized backend + frontend deployment
├── pyproject.toml                       # Python tooling, ruff, mypy, pytest config
├── requirements.txt                     # Pinned Python dependencies
├── .env.example                         # Safe environment variable template
├── START_COREGUARD.bat                  # One-click Windows launcher (:8002 & :3002)
├── STOP_COREGUARD.bat                   # Clean shutdown script
└── README.md                            # Complete developer & operator manual
```

---

## 4. Machine Learning Design (`ml/train_models.py`)

### 4.1 Feature Engineering (12 Deterministic Signals)
Every analyzed artifact produces an exact 12-element numeric vector:
1. `nested_loop_depth` (int, 0–5)
2. `obsolete_table_density` (float, obsolete table hits per 100 LOC)
3. `standard_table_mutations` (int, direct `INSERT`/`UPDATE`/`MODIFY`/`DELETE` on standard tables)
4. `select_star_count` (int)
5. `unreleased_api_count` (int)
6. `missing_auth_checks` (int)
7. `dynamic_sql_risk` (int)
8. `lines_of_code` (int)
9. `error_burst_rate` (float, errors/min from Basis logs)
10. `memory_ratio` (float, heap+EM usage / limit ratio `0.0–1.5`)
11. `lock_wait_events` (int, Enqueue/DB lock wait events)
12. `rfc_timeout_count` (int)

### 4.2 Dual-Model Pipeline
- **Classifier (`risk_model.joblib`):** `lightgbm.LGBMClassifier` (with `sklearn.calibration.CalibratedClassifierCV` / probability calibration and `StratifiedKFold` evaluation) predicting 4 classes: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- **Regressor (`effort_model.joblib`):** `lightgbm.LGBMRegressor` predicting `remediation_hours` (continuous effort hours).
- **Attribution Engine:** Computes global normalized `feature_importances_` combined with per-sample feature deviation weights (`feature_value * importance`) so the UI displays a faithful per-incident **ML Feature Attribution** bar chart!

---

## 5. API & SSE Event Contracts

### 5.1 REST Endpoints (`:8002/api/v1`)
- `GET /health` — Service health, ML model status, ChromaDB count, active LLM provider, SQLite ledger chain status.
- `GET /metrics` — Operational observability counters (total runs, average confidence, approval rate, tool latencies).
- `GET /presets` — Returns the 4 curated SAP ECC / Basis scenarios.
- `GET /mcp/tools` — Dynamically invokes MCP `stdio_client -> list_tools()` and returns live tool schemas.
- `POST /analyze/stream` — Executes the full Confidence-Gated ReAct agent and returns `text/event-stream`.
- `POST /transports/approve` — Executes HITL gate check and calls MCP `stage_governed_transport` (or records rejection).
- `GET /ledger` — Lists persisted governed transport & audit records from SQLite.
- `GET /ledger/verify` — Verifies cryptographic integrity of the entire SHA-256 hash chain.

### 5.2 SSE Event Types
1. `thought` — Agent reasoning step (`step`, `title`, `detail`, `timestamp`)
2. `mcp_discovery` — Live MCP `list_tools` response (`tools`, `transport`, `latency_ms`)
3. `tool_call` — MCP `call_tool` invocation (`tool`, `arguments`)
4. `ml_prediction` — Structured ML output (`risk_tier`, `confidence`, `predicted_hours`, `hours_saved`, `feature_attributions`)
5. `observation` — Tool execution summary (`tool`, `summary`, `latency_ms`, `payload`)
6. `diff_ready` — Complete before/after modernized ABAP/SQL + Basis runbook + before/after Clean Core Score + SAP Note citations
7. `awaiting_approval` — Confidence Gate decision (`confidence_score`, `gate_status`, `pending_token`, `requires_senior_review`)
8. `completed` — Final summary event

---

## 6. SQLite Schema (`coreguard_audit.db`)

```sql
CREATE TABLE IF NOT EXISTS approval_tokens (
    token TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    scenario_title TEXT NOT NULL,
    artifact_type TEXT NOT NULL,
    risk_tier TEXT NOT NULL,
    confidence_score REAL NOT NULL,
    clean_core_before INTEGER NOT NULL,
    clean_core_after INTEGER NOT NULL,
    hours_saved REAL NOT NULL,
    modernized_code TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transport_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transport_id TEXT UNIQUE NOT NULL,
    run_id TEXT NOT NULL,
    approval_token TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('APPROVED_STAGED', 'REJECTED')),
    scenario_title TEXT NOT NULL,
    risk_tier TEXT NOT NULL,
    clean_core_before INTEGER NOT NULL,
    clean_core_after INTEGER NOT NULL,
    hours_saved REAL NOT NULL,
    target_package TEXT NOT NULL,
    modernized_code_sha256 TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    entry_hash TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL
);
```

---

## 7. Next.js 14 Command Center UI Layout (`:3002`)

```text
+---------------------------------------------------------------------------------------------------+
| CoreGuard SAP  |  S/4HANA Clean-Core & Basis Governance Copilot   [Live MCP Connected] [LLM Mode] |
+---------------------------------------------------------------------------------------------------+
| EXECUTIVE ROI BAR:  Clean-Core Score: 24 -> 96 (+72) | Est. Hours Saved: 14.5h | ML Risk: CRITICAL | Gate: AWAITING HITL |
+------------------------------------------------------------------+--------------------------------+
| MAIN WORKBENCH (65%)                                             | LIVE AGENT & MCP TRACE (35%)   |
| [Scenario Presets: SD Pricing | FI Journal | Basis Crash | Cloud] |                              |
| [Input Editor: ABAP / SQL / ST22 / SM21 / dev_w* + Run Agent]    | > Thought: Analyzing input...  |
|                                                                  | > MCP list_tools(): 5 tools    |
| [Tabs: Side-by-Side Diff | Basis Root-Cause | ML Attribution]    | > call_tool: scan_legacy_abap  |
|   Legacy ECC (Level D)      |  Clean-Core Level A (RAP/CDS/EML)  | > call_tool: predict_risk_ml   |
|   SELECT * FROM konv ...    |  SELECT ... FROM I_BillingDoc...   | > call_tool: search_rag        |
|                                                                  | > Verifier: Score 24 -> 96     |
| [HITL SAFETY GATE]: Confidence 0.91 >= 0.75 · Approver + Token   | > Gate: Awaiting Human Signoff |
|   [Approve & Stage Transport]   [Reject / Architect Review]      |                                |
|                                                                  | [Discovered MCP Tools Drawer]  |
| [SQLite SHA-256 Audit Ledger Table] · [Verify Chain Integrity]   |                                |
+------------------------------------------------------------------+--------------------------------+
```
