# Phase 2 — Requirement Analysis & SAP Domain Specification: CoreGuard SAP

**Document ID:** CG-SDLC-02  
**Version:** 1.0.0  

---

## 1. Functional Requirements (`FR`)

### 1.1 MCP Server & Dynamic Discovery (`FR-001` – `FR-006`)
- **FR-001:** The platform MUST implement a real Model Context Protocol server using the official `mcp` Python SDK (`FastMCP`) running over `stdio` transport.
- **FR-002:** The backend agent MUST spawn/connect to the MCP server via `mcp.ClientSession` and `stdio_client`, call `session.initialize()`, and dynamically discover tools via `session.list_tools()`.
- **FR-003:** All tool executions MUST invoke `session.call_tool(name, arguments)` and return structured JSON payloads validated against Pydantic schemas.
- **FR-004:** The backend MUST expose discovered MCP tool schemas (`name`, `description`, `inputSchema`) over HTTP (`GET /api/v1/mcp/tools`) and emit an `mcp_discovery` SSE event during every agent run so the UI displays live protocol discovery.
- **FR-005:** All 5 required MCP tools MUST be independently invocable via CLI/MCP Inspector as well as through the FastAPI orchestrator.
- **FR-006:** Tool failure MUST produce structured error observations without crashing the FastAPI server or silently bypassing safety gates.

### 1.2 Tool 1 — `scan_legacy_abap_sql` (`FR-007` – `FR-011`)
- **FR-007:** Detect S/4HANA obsolete or replaced SAP tables (`KONV`, `BSEG`, `VBUK`, `VBUP`, `MKPF`, `MSEG`, `GLT0`, `FAGLFLEXT`, `COEP`, `KNA1`, `LFA1`, `MARA`, `MAKT`, `VBAK`, `VBAP`, `BKPF`) and map each to its S/4HANA Simplification Note and C1-released successor.
- **FR-008:** Detect direct standard-table write operations (`INSERT`, `UPDATE`, `MODIFY`, `DELETE` targeting SAP standard tables instead of RAP EML / released BOs).
- **FR-009:** Detect `SELECT *` and `SELECT SINGLE *` performance & upgrade-coupling anti-patterns.
- **FR-010:** Detect nested `SELECT` inside `LOOP AT` / `DO` / `WHILE` / `SELECT ... ENDSELECT` patterns (computing maximum `nested_loop_depth`).
- **FR-011:** Detect unreleased SAP APIs (`SY-DATUM`, `SY-UNAME`, `GUI_UPLOAD`, `WS_UPLOAD`, `RFC_READ_TABLE`, `REUSE_ALV_GRID_DISPLAY`, `BAPI_SALESORDER_CREATEFROMDAT2`, `BAPI_ACC_DOCUMENT_POST`, `CALL TRANSACTION` BDC), missing `AUTHORITY-CHECK`, and dynamic SQL injection (`WHERE (lv_where)`), outputting Clean Core Level (`A`–`D`), Clean Core Score (`0`–`100`), line-numbered findings, and deterministic static feature counts.

### 1.3 Tool 2 — `triage_basis_system_logs` (`FR-012` – `FR-015`)
- **FR-012:** Parse SAP `ST22` short dump excerpts (`TSV_TNEW_PAGE_ALLOC_FAILED`, `SYSTEM_NO_ROLL`, `TIME_OUT`, `DBIF_RSQL_SQL_ERROR`, `COMPUTE_INT_PLUS_OVERFLOW`, `RFC_COMMUNICATION_FAILURE`).
- **FR-013:** Parse SAP `SM21` system log codes (`R68` rollback, `Q02`/`Q0V` dispatcher, `BY4`/`BY2`/`BYM` DB SQL error, `AB0`/`AB1` short dump, `EA1`/`F3T` enqueue/RFC).
- **FR-014:** Parse SAP `dev_w*` developer trace snippets (`C-STACK`, `ThCallHooks`, `DpWpDynLock`, `ENQHISOVR` lock table overflow, `gw/conn_timeout`, Extended/Heap Memory allocation numbers).
- **FR-015:** Reconstruct root-cause cascading failure chains (e.g., Unbounded ABAP internal table -> Extended/Heap exhaustion -> Enqueue/DB Lock Wait -> RFC Timeout), extract Basis telemetry features (`error_burst_rate`, `memory_ratio`, `lock_wait_events`, `rfc_timeout_count`), and prescribe both **Basis `RZ10`/`ENSA2` mitigations** and **ABAP permanent code fixes**.

### 1.4 Tool 3 — `predict_migration_and_risk_ml` (`FR-016` – `FR-019`)
- **FR-016:** Load a real trained Scikit-Learn / LightGBM artifact (`ml/artifacts/risk_model.joblib` & `effort_model.joblib`) trained reproducibly via `ml/train_models.py` on a documented multi-feature SAP engineering & Basis telemetry corpus (`ml/data/sap_migration_corpus.csv`).
- **FR-017:** Compute predictions from 12 engineered static-code & Basis telemetry features:
  1. `nested_loop_depth`
  2. `obsolete_table_density`
  3. `standard_table_mutations`
  4. `select_star_count`
  5. `unreleased_api_count`
  6. `missing_auth_checks`
  7. `dynamic_sql_risk`
  8. `lines_of_code`
  9. `error_burst_rate`
  10. `memory_ratio`
  11. `lock_wait_events`
  12. `rfc_timeout_count`
- **FR-018:** Return `risk_tier` (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), `risk_probabilities`, `predicted_remediation_hours`, `estimated_hours_saved`, `confidence_score`, and ranked `feature_importances` (combining global model attribution with per-sample feature contributions).
- **FR-019:** Support deterministic reproducibility (`random_state=42`) and emit saved holdout validation metrics (`accuracy`, `f1_macro`, `roc_auc_ovr`, `mae_hours`, `r2_hours`).

### 1.5 Tool 4 — `search_clean_core_rag` (`FR-020` – `FR-022`)
- **FR-020:** Persist and query a real ChromaDB vector collection (`coreguard_sap_knowledge`) seeded with curated S/4HANA Simplification Items, C1-released API rules, ABAP Cloud / RAP EML migration patterns, and SAP Basis runbooks (citing real SAP Notes `2220005`, `2198647`, `2206980`, `2176077`, `2270335`, `2438131`, `2917868`).
- **FR-021:** Use deterministic/local embeddings (`nomic-embed-text` via Ollama when reachable, or a high-quality deterministic offline hashing/TF-IDF dense embedder baked into ChromaDB `EmbeddingFunction` so ChromaDB works with zero external network failures).
- **FR-022:** Return top-k ranked documents with similarity scores, SAP Note IDs, Clean Core Level tags, and target C1 API replacements.

### 1.6 Tool 5 — `stage_governed_transport` & HITL Governance (`FR-023` – `FR-026`)
- **FR-023:** Strictly enforce a Human-in-the-Loop (HITL) pre-condition: if `human_approved` is `False`, or `approval_token` does not match a valid pending staging request issued after confidence-gate evaluation, the tool MUST reject staging with `PERMISSION_DENIED_HITL_REQUIRED` and write nothing to the transport ledger.
- **FR-024:** Upon explicit human approval via UI/API, persist a governed transport request (`SAPK900xxx`), run ID, target Clean Core Level, modernized code artifact, ML risk snapshot, approver identity, and timestamp to SQLite (`backend/data/coreguard_audit.db`).
- **FR-025:** Compute a chained SHA-256 cryptographic hash (`prev_hash + canonical_payload`) for every ledger entry and expose a `GET /api/v1/ledger/verify` endpoint that re-computes and validates the entire hash chain against tampering.
- **FR-026:** Allow explicit **Reject / Request Architect Review** action recorded in the audit log without creating an active transport.

### 1.7 Confidence-Gated Agent & Command Center UI (`FR-027` – `FR-032`)
- **FR-027:** FastAPI SSE endpoint (`POST /api/v1/analyze/stream`) streams live agent execution phases (`thought`, `mcp_discovery`, `tool_call`, `ml_prediction`, `observation`, `diff_ready`, `awaiting_approval`, `completed`) with zero-buffered chunk delivery.
- **FR-028:** Provide at least 4 high-impact SAP preset scenarios covering:
  1. **SD Order-to-Cash Pricing & Status Legacy Z-Report** (`KONV`, `VBUK`, nested `SELECT` in `LOOP`, `SELECT *`, `SY-DATUM`) -> refactored to `I_SalesOrderTP` / `I_BillingDocumentItemPrcgElmnt` / `CL_ABAP_CONTEXT_INFO`.
  2. **FI Universal Journal Direct Table Mutation** (`UPDATE BSEG`, `SELECT * FROM BKPF`, `BAPI_ACC_DOCUMENT_POST`, missing `AUTHORITY-CHECK`) -> refactored to RAP EML `MODIFY ENTITIES OF I_JournalEntryTP` + `I_JournalEntryItem`.
  3. **SAP Basis Cascading Production Outage** (`ST22 TSV_TNEW_PAGE_ALLOC_FAILED` + `SM21 R68/BY4/AB0` + `dev_w0 ENQHISOVR` lock overflow & `RFC_COMMUNICATION_FAILURE` + culprit `ZMM_STOCK_SYNC` on `MKPF`/`MSEG`) -> Basis `RZ10`/`ENSA2` runbook + `I_MaterialDocumentItem` `PACKAGE SIZE` fix.
  4. **Clean-Core Compliant Cloud-Ready Baseline** (ABAP Cloud RAP Class using `I_Product` & `CL_ABAP_CONTEXT_INFO`) -> validates Level A (`Score >= 95`) and `LOW` risk tier (proves zero false-positive panic!).
- **FR-029:** UI MUST render Top Executive ROI Bar, Side-by-Side Diff Viewer, ML Feature Attribution Chart, 1-Click HITL Approval Gate, SQLite SHA-256 Audit Ledger Table, and Live MCP Execution Trace Right Panel.
- **FR-030:** UI MUST support live editing / pasting custom ABAP, SQL, or Basis logs and re-running the full MCP + ML + RAG + Agent pipeline on the fly during Monday's live demo.

---

## 2. Non-Functional Requirements (`NFR`)

| ID | Category | Requirement | Target / Verification |
|---|---|---|---|
| **NFR-001** | Performance | Deterministic scan + ML + RAG + MCP roundtrip latency | `< 2.5s` excluding optional remote LLM latency; SSE first event `< 250ms` |
| **NFR-002** | Reliability | Zero hard failure if cloud LLM keys are missing or rate-limited | Seamless fallback cascade: Groq -> Gemini -> Ollama `llama3` -> Deterministic Rule-Grounded Synthesizer |
| **NFR-003** | Port Isolation | Zero interference with user's existing portfolio (`3000`/`8001`) | Backend strictly on `8002`, Frontend strictly on `3002` |
| **NFR-004** | Security | OWASP LLM01/05/06 compliance & zero dynamic code execution (`eval`/`exec`) | Static AST/regex parsing only; HITL gate enforced server-side |
| **NFR-005** | Auditability | Tamper-evident transport governance | Chained SHA-256 ledger in SQLite + server-side `verify` endpoint |
| **NFR-006** | Determinism | Reproducible ML artifacts & repeatable tests | Fixed seeds, deterministic scanner scoring, reproducible `train_models.py` |
| **NFR-007** | Maintainability | Clean modular separation, typed schemas, linting & static type checking | `ruff`, `mypy`, `tsc --noEmit`, Pytest suite passing 100% |
| **NFR-008** | Usability | Executive visual clarity for live presentation & 1080p screen recording | High-contrast dark enterprise cockpit, clear hierarchy, responsive layout |

---

## 3. SAP S/4HANA & Basis Domain Knowledge Matrix (Curated Corpus Seed)

| Domain ID | Legacy Artifact / Fault | S/4HANA / Basis Reality | C1 / Clean Core / Runbook Action | Primary SAP Note |
|---|---|---|---|---|
| **SIM-SD-001** | `KONV` direct read/write | Replaced by `PRCD_ELEMENTS` | Use `I_SalesDocumentItemPrcgElmnt` / `I_BillingDocumentItemPrcgElmnt` | `2220005` |
| **SIM-SD-002** | `VBUK` / `VBUP` status tables | Eliminated; status fields moved to `VBAK`/`VBAP`/`LIKP`/`LIPS` | Use `I_SalesDocument` / `I_DeliveryDocument` CDS views | `2198647` |
| **SIM-MM-001** | `MKPF` / `MSEG` / `MARD` | Consolidated into `MATDOC` | Use `I_MaterialDocumentItem` / `I_ProductStock` | `2206980` |
| **SIM-FI-001** | `BSEG` / `BKPF` / `GLT0` / `COEP` | Subsumed into `ACDOCA` Universal Journal | Use `I_JournalEntryItem` (read) & `I_JournalEntryTP` (RAP EML write) | `2176077` |
| **SIM-BP-001** | `KNA1` / `LFA1` / `BUT000` | Unified Business Partner model | Use `I_BusinessPartner` / `I_Customer` / `I_Supplier` | `2265093` |
| **SIM-MD-001** | `MARA` / `MAKT` direct SELECT | Unreleased transparent tables in ABAP Cloud | Use `I_Product` / `I_ProductText` | `2267140` |
| **SIM-ABAP-001** | `SY-DATUM` / `SY-UNAME` / `SY-UZEIT` | `SYST` direct access prohibited in ABAP Cloud | Use `cl_abap_context_info=>get_system_date( )` / `get_user_technical_name( )` | Clean Core Level A |
| **SIM-ABAP-002** | `BAPI_SALESORDER_CREATEFROMDAT2` / `CHANGE` | Classic BAPI (Level C/B) | Use RAP EML `MODIFY ENTITIES OF I_SalesOrderTP` | ABAP Cloud RAP |
| **SIM-ATC-001** | `SELECT *` & nested `SELECT` in `LOOP` | N+1 DB roundtrips & schema coupling | Explicit projection + `JOIN` / `FOR ALL ENTRIES` / CDS Associations | `2438131` / `2270335` |
| **BASIS-MEM-001** | `TSV_TNEW_PAGE_ALLOC_FAILED` / `SYSTEM_NO_ROLL` | Work process EM/Heap exhaustion from unbounded internal table | Tune `ztta/roll_extension`, `abap/heap_area_total`; add `PACKAGE SIZE` to ABAP | `2085980` |
| **BASIS-ENQ-001** | `ENQHISOVR` / `SM12` overflow / `SM21 R68` | Lock table saturated by unchunked LUW or missing `COMMIT` | Inspect `ENQHISOVR`, tune `enq/table_size` / ENSA2 `max_locks`, batch LUW commits | `2917868` |
| **BASIS-RFC-001** | `RFC_COMMUNICATION_FAILURE` / `TIME_OUT` | Work processes blocked on DB locks or `rdisp/max_wprun_time` exceeded | Clear stuck `SM50`/`SM37`, optimize indexes (`ST04`), tune `gw/conn_timeout` | `1551754` |

---

## 4. Requirements Traceability Matrix (`RTM`)

| Requirement Range | Architecture Module | Test Suite Verification |
|---|---|---|
| `FR-001` – `FR-006` | `mcp_server/server.py`, `mcp_server/client.py` | `tests/test_mcp_protocol.py` |
| `FR-007` – `FR-011` | `backend/app/engines/abap_scanner.py` | `tests/test_abap_scanner.py` |
| `FR-012` – `FR-015` | `backend/app/engines/basis_triager.py` | `tests/test_basis_triager.py` |
| `FR-016` – `FR-019` | `ml/train_models.py`, `backend/app/engines/ml_predictor.py` | `tests/test_ml_pipeline.py` |
| `FR-020` – `FR-022` | `backend/app/engines/rag_store.py` | `tests/test_rag_store.py` |
| `FR-023` – `FR-026` | `backend/app/engines/audit_ledger.py`, `backend/app/api/routes.py` | `tests/test_hitl_and_ledger.py` |
| `FR-027` – `FR-030` | `backend/app/agent/orchestrator.py`, `frontend/` | `tests/test_api_sse.py`, Browser E2E |
