# Phase 1 — Planning & Scoping: CoreGuard SAP

**Document ID:** CG-SDLC-01  
**Version:** 1.0.0  
**Status:** Approved for Autonomous Build Execution  

---

## 1. Executive Vision & Problem Statement

Enterprise SAP customers migrating from **SAP ECC 6.0** to **SAP S/4HANA** under **RISE with SAP** face three systemic blockers that stall transformation programs and inflate consulting delivery costs:

1. **Non-Clean-Core Custom Code Debt:** Decades of Z-programs (`Z*`/`Y*`), user exits, direct writes to standard SAP tables (`KONV`, `BSEG`, `VBUK`, `MSEG`), `SELECT *`, nested `SELECT`-in-`LOOP` anti-patterns, and unreleased internal API calls fail S/4HANA ABAP Test Cockpit (`ABAP_CLOUD_READINESS` / Clean Core Level A–D) checks and break on every upgrade.
2. **Cascading SAP Basis Production Incidents:** Unoptimized custom ABAP code and memory-unbounded queries cause `TSV_TNEW_PAGE_ALLOC_FAILED` (`ST22` short dumps), `DBIF_RSQL_SQL_ERROR`, `SYSTEM_NO_ROLL`, `TIME_OUT`, Enqueue Lock Table Overflows (`SM12` / `ENQHISOVR`), `SM21` syslog cascades (`R68`, `BY4`, `AB0`), and `RFC_COMMUNICATION_FAILURE` across `dev_w*` work processes.
3. **AI Governance & Trust Gap:** Consulting leadership and Fortune-500 SAP Basis/Security teams cannot allow an autonomous LLM to blindly modify production ABAP transports (`CTS` / `STMS`) without deterministic verification, quantified ML risk scoring, SAP-Note citations, and cryptographic **Human-in-the-Loop (HITL)** approval gates.

**CoreGuard SAP** solves all three problems in one unified, live, inspectable platform built for SAP PartnerEdge consulting teams and enterprise Basis/ABAP transformation architects.

---

## 2. Target Audience & Stakeholder Personas

| Persona | Primary Need | Key Value Demonstrated by CoreGuard SAP |
|---|---|---|
| **SAP PartnerEdge US Leadership / Practice VP** | Differentiated IP accelerator for RISE with SAP & S/4HANA deals | Executive ROI Bar: Clean-Core Score improvement, Hours Saved, ML Risk Tier, and Governed HITL safety |
| **Lead S/4HANA Solution Architect** | Rapid Clean-Core Level A–D remediation from ECC to ABAP Cloud / RAP | Side-by-side Legacy ABAP vs. C1-Released CDS / RAP EML code diff grounded in SAP Simplification Notes |
| **SAP Basis / Operations Engineer** | Fast correlation across `ST22` dumps, `SM21` syslogs, and `dev_w*` traces | Automated root-cause chain extraction, `RZ10`/`ENSA2` parameter tuning, and ABAP package-size fixes |
| **Enterprise AI / Risk & Security Officer** | Zero unauthorized production changes; full auditability | Confidence-Gated ReAct execution, `stage_governed_transport` blocked until HITL approval, SQLite SHA-256 audit ledger |

---

## 3. Product Scope Boundaries

### 3.1 In Scope (Production Build v1.0)
- **Independent Workspace & Isolation:** Dedicated codebase in `z:\SAP`, isolated Python 3.12 `.venv`, Backend on port `8002`, Frontend on port `3002`.
- **Real MCP Server & Client (`mcp` SDK / `FastMCP`):**
  1. `scan_legacy_abap_sql` — Deterministic AST/regex/token scanner for Clean Core Level A–D violations, S/4HANA obsolete tables, SQL anti-patterns, missing `AUTHORITY-CHECK`, dynamic SQL injection risk, and unreleased API usage.
  2. `triage_basis_system_logs` — Multi-artifact SAP Basis log parser (`ST22` short dumps, `SM21` syslog codes, `dev_w*` work-process traces, `SM12`/`ENQHISOVR` lock overflow signatures).
  3. `predict_migration_and_risk_ml` — Trained LightGBM / Scikit-Learn model predicting Risk Tier (`LOW` / `MEDIUM` / `HIGH` / `CRITICAL`), Predicted Remediation Hours, Confidence Score, and ranked Feature Importances.
  4. `search_clean_core_rag` — ChromaDB vector search across curated S/4HANA Simplification Items, C1-released API catalog, ABAP Cloud / RAP EML patterns, and Basis troubleshooting runbooks.
  5. `stage_governed_transport` — Write tool strictly gated behind explicit human approval (`approval_token` + `approved_by`), persisting governed transport remediation records to SQLite with chained SHA-256 audit hashes.
- **Confidence-Gated Agentic Loop (FastAPI + SSE):**
  - Multi-step ReAct orchestrator dynamically querying the MCP server via `stdio_client` (`list_tools` -> `call_tool`).
  - Provider cascade: **Groq API** (when `GROQ_API_KEY` set) -> **Gemini API** (when `GEMINI_API_KEY` set) -> **Local Ollama (`llama3`)** -> **Deterministic Structured Synthesizer** (guarantees 100% reliability even offline or under rate limits).
  - Live Server-Sent Events (SSE) stream emitting typed events (`thought`, `mcp_discovery`, `tool_call`, `ml_prediction`, `observation`, `diff_ready`, `awaiting_approval`, `error`).
- **Next.js 14 + TypeScript + Tailwind Command Center UI:**
  - Executive ROI Bar (Clean-Core Score Before -> After, Estimated Hours Saved, ML Risk Tier, Confidence Gate badge).
  - Scenario Presets (4 real-world SAP ECC ABAP/SQL & Basis crash-log scenarios) + Custom Code/Log Input Editor.
  - Side-by-Side Legacy vs. Clean-Core Modernized ABAP/SQL diff viewer with SAP Note annotations.
  - ML Feature Attribution interactive chart + Risk / Confidence telemetry cards.
  - 1-Click **"Approve & Stage Transport"** & **"Reject / Request Revision"** HITL Safety Gate.
  - Live SQLite Transport & SHA-256 Audit Ledger table with cryptographic integrity verification badge.
  - Right Panel: Live streaming MCP Tool Discovery (`list_tools` schemas) & Agent Execution Trace.
- **Automated Verification & DevSecOps:** Pytest suite (ML training/metrics, MCP `stdio_client` tools, deterministic scanners, RAG, HITL enforcement, SHA-256 verification, FastAPI SSE), `ruff`, `mypy`, `pip-audit`, Next.js `tsc` & production build, plus live browser E2E testing.

### 3.2 Out of Scope (Explicit Non-Goals for v1.0)
- Live RFC/OData connection into a customer's proprietary production SAP NetWeaver/S/4HANA system (simulated safely via realistic SAP ABAP/Basis artifacts and governed transport staging in SQLite).
- Direct execution of arbitrary ABAP code or unverified transport imports into STMS without external Basis release.
- Multi-tenant enterprise SSO/IdP federation (documented in Phase 6/7 progressive deployment & security roadmap; local demo uses role-labeled operator sign-off).

---

## 4. Executive ROI & KPI Definitions

| KPI | Definition & Formula | Target Impact |
|---|---|---|
| **Clean-Core Score (0–100)** | `max(0, 100 - sum(finding_severity_weights))` aligned to SAP Clean Core Levels A (90–100), B (75–89), C (50–74), D (<50) | Typically lifts legacy ECC code from `18–45` (Level D) to `92–100` (Level A) |
| **Estimated Hours Saved** | `(ml_predicted_manual_hours - automated_review_hours)` where automated review is `0.25 * ml_predicted_manual_hours` bounded by `[1.5, ml_hours - 0.5]` | 65%–75% acceleration per custom Z-object / incident triage |
| **ML Risk Tier** | Calibrated classifier output (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) from LightGBM/Sklearn over 12 engineered static + telemetry features | Deterministic + statistical prioritization for S/4HANA wave planning |
| **Confidence Gate** | Composite confidence `min(ml_confidence, rag_grounding_score, verifier_score)` compared against policy threshold (`>= 0.75` auto-eligible for HITL staging; `< 0.75` flagged for Senior Architect review) | Prevents hallucinated ABAP fixes from reaching transport staging |

---

## 5. RACI & Milestone Execution Schedule

| Milestone | Phase | Owner | Verification Artifact |
|---|---|---|---|
| **M1** | Planning & Requirements Freeze | Architecture & Product Lead | `docs/00`–`docs/09` signed off |
| **M2** | Isolated Env, ML Pipeline & ChromaDB Seed | ML & Data Engineering | `ml/artifacts/risk_model.joblib`, `ml/artifacts/metrics.json`, ChromaDB persistent store |
| **M3** | FastMCP Server (5 Tools) & Audit Ledger | Platform & Governance Engineering | `mcp_server/server.py`, `mcp_server/client.py`, `backend/audit_db.py` |
| **M4** | FastAPI Confidence-Gated Agent & SSE API | AI Systems Engineering | `backend/app/main.py` listening on `:8002` |
| **M5** | Next.js 14 Command Center Workbench | Frontend Engineering | `frontend/` listening on `:3002` |
| **M6** | Automated Pytest + DevSecOps + Browser E2E | QA & DevSecOps | All tests green, `ruff`/`mypy`/`tsc`/`build` clean, browser walkthrough verified |
