<div align="center">

<img src="docs/assets/hero-banner.svg" alt="CoreGuard SAP — Enterprise SAP S/4HANA 2025 Clean Core Governance" width="100%" />

<br/><br/>

[![DevSecOps CI](https://github.com/HUNTER-X0s/CoreGuard_SAP/actions/workflows/ci.yml/badge.svg)](https://github.com/HUNTER-X0s/CoreGuard_SAP/actions/workflows/ci.yml)
![SAP S/4HANA 2025](https://img.shields.io/badge/SAP_S%2F4HANA-2025_Clean_Core-0B63CE?style=flat-square&logo=sap&logoColor=white)
![FastMCP](https://img.shields.io/badge/MCP-FastMCP_stdio_Pool-6366F1?style=flat-square)
![Next.js 14](https://img.shields.io/badge/Next.js-14.2.35-000000?style=flat-square&logo=nextdotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.119-009688?style=flat-square&logo=fastapi&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-4.7-10B981?style=flat-square)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_RAG-F59E0B?style=flat-square)
![Tests](https://img.shields.io/badge/Pytest-22%2F22_Passing-16A34A?style=flat-square&logo=pytest&logoColor=white)

<br/>

[![Stars](https://img.shields.io/github/stars/HUNTER-X0s/CoreGuard_SAP?style=social)](https://github.com/HUNTER-X0s/CoreGuard_SAP/stargazers)
&nbsp;
[![Forks](https://img.shields.io/github/forks/HUNTER-X0s/CoreGuard_SAP?style=social)](https://github.com/HUNTER-X0s/CoreGuard_SAP/network/members)
&nbsp;
[![Last Commit](https://img.shields.io/github/last-commit/HUNTER-X0s/CoreGuard_SAP?style=flat-square&color=0B63CE)](https://github.com/HUNTER-X0s/CoreGuard_SAP/commits/main)
&nbsp;
[![Issues](https://img.shields.io/github/issues/HUNTER-X0s/CoreGuard_SAP?style=flat-square&color=475569)](https://github.com/HUNTER-X0s/CoreGuard_SAP/issues)

<p>
  <a href="#-why-coreguard-sap"><b>Overview</b></a> &nbsp;&bull;&nbsp;
  <a href="#-architecture"><b>Architecture</b></a> &nbsp;&bull;&nbsp;
  <a href="#-measured-performance"><b>Benchmarks</b></a> &nbsp;&bull;&nbsp;
  <a href="#-s4hana-2025-coverage"><b>SAP Rules</b></a> &nbsp;&bull;&nbsp;
  <a href="#-quick-start"><b>Quick Start</b></a> &nbsp;&bull;&nbsp;
  <a href="#-security--governance"><b>Security</b></a> &nbsp;&bull;&nbsp;
  <a href="#-7-phase-sdlc-documentation"><b>SDLC Docs</b></a>
</p>

</div>

---

## &#x2728; Why CoreGuard SAP?

Modernizing legacy SAP ECC custom code for **SAP S/4HANA 2025**, **RISE with SAP**, and **ABAP Cloud** is rarely blocked by syntax alone—it is blocked by **obsolete transparent tables**, **production memory/lock outages**, **unpredictable remediation effort**, and **audit governance**.

**CoreGuard SAP** brings all four into one fast, minimal, production-grade command center:

- **Real Protocol-Level Tooling** &mdash; Exposes 5 structured tools via a live **Model Context Protocol (`FastMCP`)** server over JSON-RPC `stdio`, backed by a persistent warm subprocess pool for **sub-70 ms** end-to-end assessments.
- **SAP S/4HANA 2025 Clean Core Levels A&ndash;D** &mdash; Deterministically detects obsolete ECC tables, direct standard-table writes, dynamic SQL injection vectors, `SELECT *`, nested `SELECT`-in-`LOOP`, missing `AUTHORITY-CHECK` controls, and unreleased APIs—then synthesizes **C1-released CDS & RAP EML (`COMMIT ENTITIES`)** target code and re-scans to verify Level A compliance.
- **Basis Production Incident Diagnostics** &mdash; Parses `ST22` short dumps, `SM21` system logs, `SM12`/`ENQHISOVR` lock overflows, and `dev_w*` developer traces into correlated root-cause timelines with `RZ10`/`ENSA2` mitigations and permanent ABAP fixes.
- **Calibrated ML Risk & Effort Estimation** &mdash; Native **LightGBM** multiclass risk classifier and effort regressor (`1,800` records, `12` static-code & Basis telemetry features) with SciPy temperature calibration and per-sample feature attributions.
- **Strict Human-Gated Transport Ledger** &mdash; Staging is locked behind authenticated sessions and server-issued single-use approval tokens, recording every staged or rejected change request in a **SHA-256 hash-chained SQLite (WAL)** ledger with one-click integrity verification.

---

## &#x1F3D7;&#xFE0F; Architecture

<img src="docs/assets/architecture-flow.svg" alt="CoreGuard SAP Warm FastMCP Architecture Flow" width="100%" />

<br/>

<details>
<summary><b>&#x1F50D; Expand interactive request sequence diagram (Mermaid)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Architect as Authenticated Reviewer
    participant UI as Next.js 14 Workbench (:3002)
    participant API as FastAPI + SSE (:8002)
    participant MCP as Warm FastMCP Pool (stdio)
    participant ML as LightGBM + ChromaDB
    participant DB as SQLite WAL Ledger

    Architect->>UI: Select sample or paste ABAP / Basis logs
    UI->>API: POST /api/v1/analyze/stream (Bearer token)
    API->>MCP: list_tools()
    MCP-->>API: 5 discovered tools (~3 ms)
    API->>MCP: call_tool("scan_legacy_abap_sql")
    MCP-->>API: Findings + Clean Core Level A-D (~4 ms)
    opt Basis Logs Provided
        API->>MCP: call_tool("triage_basis_system_logs")
        MCP-->>API: Root-cause sequence + telemetry
    end
    API->>MCP: call_tool("predict_migration_and_risk_ml")
    MCP->>ML: 12-feature inference + attributions
    ML-->>API: Risk tier, hours saved, probabilities (~4 ms)
    API->>MCP: call_tool("search_clean_core_rag")
    MCP->>ML: ChromaDB cosine search over SAP Notes
    ML-->>API: Top simplification notes (~5 ms)
    API->>API: Generate Level A target revision (LLM cascade / Rule Set)
    API->>MCP: call_tool("scan_legacy_abap_sql", target_code)
    MCP-->>API: Re-verified Score 100 (Level A) (~4 ms)
    API->>DB: Issue single-use pending approval token
    API-->>UI: Stream SSE events (atomic commit after 380ms settle)
    Architect->>UI: Click "Approve & Stage"
    UI->>API: POST /api/v1/transports/approve
    API->>MCP: call_tool("stage_governed_transport")
    MCP->>DB: Append chained SHA-256 entry (~8 ms roundtrip)
    DB-->>UI: Transport ID + verified digest
```

</details>

---

## &#x26A1; Measured Performance

Eliminating per-request cold Python subprocess startup (which previously imported `chromadb`, `lightgbm`, `scipy`, and `pandas` on every click) with a **single-task `anyio`-safe warm `FastMCP` `stdio` worker pool** delivered **71&times;&ndash;504&times;** lower latency while keeping genuine JSON-RPC `stdio` execution intact:

<img src="docs/assets/benchmarks.svg" alt="CoreGuard SAP Latency Benchmarks" width="100%" />

| Scenario / Operation | Cold Subprocess | Warm `FastMCP` Pool | Speedup | Verification Result |
|---|---:|---:|---:|---|
| `COEP + FAGLFLEXT + BSIS` | `4,621 ms` | **`65 ms`** | **71&times;** | `5 (D)` &rarr; `100 (A)` &middot; `10` findings |
| `VBAK write + VBUP` | `4,336 ms` | **`50 ms`** | **87&times;** | `32 (D)` &rarr; `100 (A)` &middot; `5` findings |
| `LIKP + LIPS + VBRK` | `4,116 ms` | **`34 ms`** | **121&times;** | `16 (D)` &rarr; `100 (A)` &middot; `9` findings |
| `RFC_READ_TABLE + GUI ALV` | `4,057 ms` | **`29 ms`** | **140&times;** | `72 (C)` &rarr; `100 (A)` &middot; `2` findings |
| **`Approve & Stage` gate** | `4,035 ms` | **`8 ms`** | **504&times;** | Auth-bound token + SHA-256 check |

> All timings measured live against `http://127.0.0.1:8002` with real `mcp` SDK `stdio` tool calls.

---

## &#x1F9E9; Five Live MCP Tools

| # | Tool Name | Purpose | Backing Layer |
|---:|---|---|---|
| 1 | `scan_legacy_abap_sql` | Static scanner for obsolete tables, direct writes, dynamic DML/SQL, `SELECT *`, nested `SELECT`-in-`LOOP`, unbounded loops, unreleased APIs, missing `AUTHORITY-CHECK`, and prompt-injection markers. | `backend/app/engines/abap_scanner.py` |
| 2 | `triage_basis_system_logs` | Multi-source parser for `ST22` dumps (`TSV_TNEW_PAGE_ALLOC_FAILED`, `SYSTEM_NO_ROLL`, `TIME_OUT`, `DBIF_RSQL_SQL_ERROR`), `SM21` codes (`BY4`, `EA1`, `R68`, `AB0`, `F3T`), and `dev_w*`/`ENQHISOVR` traces. | `backend/app/engines/basis_triager.py` |
| 3 | `predict_migration_and_risk_ml` | Native LightGBM multiclass risk tier + effort regression over 12 engineered features with SciPy softmax calibration and per-sample gain attributions. | `ml/artifacts/*.joblib` |
| 4 | `search_clean_core_rag` | Persistent ChromaDB cosine-similarity retrieval over curated SAP S/4HANA Simplification Notes, C1 API mappings, and Basis runbooks. | `backend/app/engines/rag_store.py` |
| 5 | `stage_governed_transport` | Write tool strictly gated behind an authenticated reviewer session, explicit approval flag, and single-use token; writes SHA-256 hash-chained records to SQLite. | `backend/app/engines/audit_ledger.py` |

---

## &#x1F4D8; S/4HANA 2025 Coverage

| Domain | Detected Legacy Objects | Target ABAP Cloud / C1-Released APIs | SAP Note |
|---|---|---|---|
| **SD Pricing** | `KONV`, `KONP` | `I_SalesDocumentItemPrcgElmnt` / `PRCD_ELEMENTS` | `2220005` |
| **SD Status & Orders** | `VBUK`, `VBUP`, `VBAK`, `VBAP`, `BAPI_SALESORDER_*` | `I_SalesDocument`, `I_SalesDocumentItem`, `I_SalesOrderTP` (RAP EML) | `2198647` |
| **SD Delivery & Billing** | `LIKP`, `LIPS`, `VBRK`, `VBRP` | `I_DeliveryDocument`, `I_DeliveryDocumentItem`, `I_BillingDocument`, `I_BillingDocumentItem` | `2198647` |
| **FI / CO Universal Journal** | `BSEG`, `BKPF`, `GLT0`, `FAGLFLEXT`, `COEP`, `BSIS`/`BSAS`, `BSID`/`BSAD`, `BSIK`/`BSAK` | `I_JournalEntryItem`, `I_JournalEntryTP` (RAP EML + `COMMIT ENTITIES`) | `2176077` |
| **MM Inventory** | `MKPF`, `MSEG`, `MARD`, `MCHB` | `I_MaterialDocumentItem`, `I_ProductStock` (`PACKAGE SIZE` streaming) | `2206980` |
| **Procurement & Invoices** | `EKKO`, `EKPO`, `RBKP`, `RSEG` | `I_PurchaseOrderAPI01`, `I_PurchaseOrderItemAPI01`, `I_SupplierInvoiceAPI01` | `2438131` |
| **Master Data & Org** | `KNA1`, `LFA1`, `MARA`, `MAKT`, `T001` | `I_Customer`, `I_Supplier`, `I_BusinessPartner`, `I_Product`, `I_ProductDescription`, `I_CompanyCode` | `2265093` / `2267140` |
| **UI & Integration** | `RFC_READ_TABLE`, `REUSE_ALV_GRID_DISPLAY`, `GUI_UPLOAD`, `CALL TRANSACTION`, `EXEC SQL`, `SY-*` | OData V4 RAP Service Exposure, `CL_ABAP_CONTEXT_INFO`, SAP Fiori Elements | `2438131` |

<details>
<summary><b>&#x1F916; ML Model Card &amp; Top Feature Importances (LightGBM v1.0.0)</b></summary>

Trained on **`1,800`** samples (`1,440` train / `360` holdout) across balanced risk tiers (`LOW: 551`, `MEDIUM: 388`, `HIGH: 372`, `CRITICAL: 489`) using native LightGBM Boosters + SciPy `L-BFGS-B` temperature scaling (`T = 1.1973`).

| Metric | Value |
|---|---|
| Holdout Accuracy | **`93.06%`** |
| Holdout Macro F1 | **`0.9286`** |
| 5-Fold CV Macro F1 | **`0.9318`** |
| ROC-AUC (One-vs-Rest) | **`0.9944`** |
| Effort Regressor R&sup2; | **`0.9962`** |
| Effort Regressor MAE | **`1.578 hrs`** |

Top contributing features (gain share from `ml/artifacts/metrics.json`):

```text
lock_wait_events          ██████████████████████  21.8%
standard_table_mutations  ████████████████████    19.8%
obsolete_table_density    █████████████████       17.4%
unreleased_api_count      ███████████             11.0%
error_burst_rate          ██████████               9.8%
nested_loop_depth         ███████                  7.3%
memory_ratio              ████                     4.2%
select_star_count         ███                      3.2%
rfc_timeout_count         ███                      2.6%
lines_of_code             ██                       2.1%
```

</details>

<details>
<summary><b>&#x1F3AE; Built-in Real-World Scenarios (4 Presets + Custom Editor)</b></summary>

1. **SD Pricing & Order Status Report (`ECC to S/4HANA`)** &mdash; Legacy `VBAK`/`VBUK`/`KONV` joins with `SELECT *`, nested `SELECT`-in-`LOOP`, `SY-*`, and `BAPI_SALESORDER_CHANGE` &rarr; refactored to `I_SalesDocument` + `I_SalesDocumentItemPrcgElmnt` + `I_SalesOrderTP`.
2. **FI Universal Journal Direct Write & Dynamic SQL** &mdash; Direct `UPDATE bseg`, `BKPF`/`GLT0` reads, dynamic `WHERE (p_where)` clause, `BAPI_ACC_DOCUMENT_POST`, and `CALL TRANSACTION 'FB02'` &rarr; refactored to `I_JournalEntryItem` + `I_JournalEntryTP` + `AUTHORITY-CHECK`.
3. **Basis P1 Incident Cascade (`ST22`, `SM21`, `dev_w0`)** &mdash; Hybrid `ZMM_STOCK_SYNC` loop on `MKPF`/`MSEG`/`MARD` correlated with `TSV_TNEW_PAGE_ALLOC_FAILED`, `EA1`/`SM12`/`ENQHISOVR` lock overflow, `R68` rollbacks, and `F3T` RFC timeouts &rarr; bounded `PACKAGE SIZE 1000` CDS read + `RZ10`/`ENSA2` runbook.
4. **ABAP Cloud Compliant Baseline (`Level A`)** &mdash; Clean reference class using `I_Product`, `I_SalesDocument`, `CL_ABAP_CONTEXT_INFO`, and `AUTHORITY-CHECK` (scores `100 / Level A` unchanged).

</details>

---

## &#x1F5A5;&#xFE0F; Enterprise UI Highlights

- **Warm Cream Collapsible Navigation Rail** (`#f6f1e8`) paired with a clean `#f7f8fa` workspace canvas, `Inter` + `JetBrains Mono` typography, and cobalt (`#0b63ce`) active states; clicking the centered `CoreGuard SAP` shield icon smoothly expands the collapsed sidebar.
- **Progressive-Disclosure Workbench** &mdash; Single-row toolbar (`Sample`, `Scope`, `Package`, `Edit Source`, `Reset`, `Run Assessment`) above a line-numbered `ABAP / Open SQL` / `Basis Logs` / `Split View` editor that glides shut once results arrive so approvals and diffs stay above the fold.
- **Flicker-Free Transitions** &mdash; Atomic buffered SSE updates (`380 ms` smooth window) prevent flash/collapse on re-runs; **Verify Integrity** uses fixed-width steady state transitions (`450 ms` check window) with click-to-copy SHA-256 digests.
- **Spaced Side-by-Side Diff Viewer** &mdash; Distinct bordered **Current Source** and **Target Revision** cards with line markers, a hairline findings table, and referenced SAP Note chips.

---

## &#x1F510; Security & Governance

- **Authentication**: Salted **PBKDF2-SHA256** (`180,000` iterations) password hashing + revocable opaque bearer sessions (`24h` TTL) stored in SQLite (`WAL` mode).
- **Strict Approval Binding**: `POST /api/v1/transports/approve` binds `approved_by` strictly to the authenticated session user, rejects unapproved staging requests (`403 PERMISSION_DENIED_HITL_REQUIRED`), and rejects forged or consumed tokens.
- **Tamper-Evident Audit Chain**: Every ledger row chains `SHA-256(prev_hash | canonical_record)` from the genesis hash; `GET /api/v1/ledger/verify` recomputes the entire chain on demand.
- **Input & Transport Hardening**: String-literal masking avoids scanner false positives; prompt-injection directives in ABAP comments cap confidence and force senior architect review; CORS allowlist + `nosniff`, `DENY`, `strict-origin-when-cross-origin`, and `Permissions-Policy` headers enabled globally.

---

## &#x1F680; Quick Start

### Option 1: Windows (One-Click)

```powershell
# 1. Create virtual environment & install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. (Optional) Configure optional cloud LLM keys
Copy-Item .env.example .env

# 3. Train ML artifacts & run full automated test suite
.\.venv\Scripts\python.exe ml\train_models.py
.\.venv\Scripts\python.exe -m pytest -v

# 4. Install frontend dependencies & launch both servers
Set-Location frontend; npm install; npm run build; Set-Location ..
.\START_COREGUARD.bat
```

- **Workspace UI:** `http://127.0.0.1:3002`
- **API & Swagger Docs:** `http://127.0.0.1:8002/docs`
- **Stop Servers:** `.\STOP_COREGUARD.bat`

### Option 2: Docker Compose

```bash
docker compose up --build
```

### Option 3: macOS / Linux (Manual)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python ml/train_models.py && pytest -v
uvicorn backend.app.main:app --host 127.0.0.1 --port 8002 &
cd frontend && npm ci && npm run build && npm run start
```

> **Note:** Cloud LLM keys (`GROQ_API_KEY`, `GEMINI_API_KEY`) are completely optional. Without them, CoreGuard SAP runs offline in milliseconds using its curated **SAP Clean Core Rule Set** + LightGBM + ChromaDB stack.

---

## &#x1F50C; API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Readiness check (ML models, ChromaDB count, ledger integrity) |
| `POST` | `/api/v1/auth/login` | Public | Sign in and receive opaque bearer session token |
| `POST` | `/api/v1/auth/register` | Public | Register a new reviewer account |
| `GET` | `/api/v1/auth/me` | Bearer | Current authenticated user profile |
| `POST` | `/api/v1/auth/logout` | Bearer | Revoke active bearer session |
| `GET` | `/api/v1/mcp/tools` | Public | Live FastMCP `list_tools()` discovery metadata |
| `GET` | `/api/v1/presets` | Bearer | Built-in SAP ECC & Basis incident scenarios |
| `GET` | `/api/v1/guidance` | Bearer | Curated SAP Simplification Notes & Basis runbooks |
| `POST` | `/api/v1/analyze/stream` | Bearer | Real-time SSE assessment pipeline |
| `POST` | `/api/v1/transports/approve` | Bearer | Human-gated approve/reject decision (`stage_governed_transport`) |
| `GET` | `/api/v1/ledger` | Bearer | Retrieve persisted transport audit ledger entries |
| `GET` | `/api/v1/ledger/verify` | Bearer | Recompute and verify full SHA-256 hash chain |
| `GET` | `/api/v1/metrics` | Bearer | In-memory operational latency & decision counters |

---

## &#x1F4C2; Repository Layout

```text
CoreGuard_SAP/
├── backend/app/
│   ├── agent/          # SSE orchestrator & LLM / Clean Core synthesis cascade
│   ├── api/            # FastAPI routes, bearer auth guard, JSONL audit logging
│   ├── engines/        # ABAP scanner, Basis triager, LightGBM, ChromaDB, Auth, SHA-256 ledger
│   ├── config.py       # Typed Pydantic settings
│   ├── main.py         # App factory, CORS, security headers, warm MCP lifespan
│   └── presets.py      # 4 real-world SAP ECC & Basis crash cascade scenarios
├── mcp_server/
│   ├── server.py       # FastMCP stdio server exposing 5 structured tools
│   └── client.py       # Task-bound persistent warm stdio session pool
├── ml/
│   ├── train_models.py # Native LightGBM + SciPy temperature calibration pipeline
│   ├── data/           # 1,800-row engineered training corpus
│   └── artifacts/      # Serialized boosters & holdout metrics.json
├── frontend/src/
│   ├── app/            # Next.js 14 App Router entry, layout, font & theme styles
│   ├── components/     # Sidebar, SourceEditor, DiffViewer, SafetyGate, Activity, Ledger, Guidance
│   └── lib/            # Typed API & SSE streaming client
├── tests/              # 22 unit, integration, MCP protocol, auth, security & edge-case tests
├── docs/               # 7-phase SDLC governance suite + animated SVG assets
└── .github/workflows/  # DevSecOps CI pipeline (Ruff, Mypy, pip-audit, Pytest, Next build)
```

---

## &#x1F4DA; 7-Phase SDLC Documentation

| Phase | Document |
|---|---|
| Index | [00_SDLC_GOVERNANCE_INDEX.md](docs/00_SDLC_GOVERNANCE_INDEX.md) |
| 1 &middot; Planning | [01_PLANNING_AND_SCOPING.md](docs/01_PLANNING_AND_SCOPING.md) |
| 2 &middot; Requirements | [02_REQUIREMENTS_ANALYSIS.md](docs/02_REQUIREMENTS_ANALYSIS.md) |
| 3 &middot; Design & Threat Model | [03_SYSTEM_ARCHITECTURE_AND_DESIGN.md](docs/03_SYSTEM_ARCHITECTURE_AND_DESIGN.md) &middot; [04_THREAT_MODEL_AND_SECURITY_DESIGN.md](docs/04_THREAT_MODEL_AND_SECURITY_DESIGN.md) |
| 4 &middot; Implementation Standards | [05_IMPLEMENTATION_AND_CODE_REVIEW_STANDARDS.md](docs/05_IMPLEMENTATION_AND_CODE_REVIEW_STANDARDS.md) |
| 5 &middot; Testing & DevSecOps | [06_TESTING_AND_DEVSECOPS_PLAN.md](docs/06_TESTING_AND_DEVSECOPS_PLAN.md) |
| 6 &middot; Deployment | [07_PROGRESSIVE_DEPLOYMENT_RUNBOOK.md](docs/07_PROGRESSIVE_DEPLOYMENT_RUNBOOK.md) |
| 7 &middot; Observability & Demo | [08_OBSERVABILITY_INCIDENT_RESPONSE_AND_MAINTENANCE.md](docs/08_OBSERVABILITY_INCIDENT_RESPONSE_AND_MAINTENANCE.md) &middot; [09_DEMO_WALKTHROUGH_SCRIPT.md](docs/09_DEMO_WALKTHROUGH_SCRIPT.md) |

---

<div align="center">

<br/>

**Built with precision for SAP S/4HANA 2025, ABAP Cloud, Basis Operations &amp; Governed Enterprise AI.**

If you find **CoreGuard SAP** useful, consider leaving a &#x2B50; on [HUNTER-X0s/CoreGuard_SAP](https://github.com/HUNTER-X0s/CoreGuard_SAP).

</div>
