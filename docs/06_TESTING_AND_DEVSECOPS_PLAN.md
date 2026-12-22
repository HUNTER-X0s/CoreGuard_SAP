# Phase 5 — Automated Testing & DevSecOps Plan: CoreGuard SAP

**Document ID:** CG-SDLC-06  
**Version:** 1.0.0  

---

## 1. Multi-Layer Testing Pyramid

| Layer | Scope | Target Files | Pass Criteria |
|---|---|---|---|
| **L1: Unit & Domain** | ABAP/SQL Clean-Core AST/pattern scanner, Basis `ST22`/`SM21`/`dev_w*` triager | `tests/test_abap_scanner.py`<br>`tests/test_basis_triager.py` | 100% detection of `KONV`, `BSEG`, `VBUK`, `MSEG`, `SELECT *`, nested loops, `TSV_TNEW_PAGE_ALLOC_FAILED`, `ENQHISOVR`; Clean-Core Level A baseline scores `>= 92` |
| **L2: ML Training & Calibration** | Dataset generation, LightGBM/Sklearn fit, metrics verification, feature attribution | `tests/test_ml_pipeline.py` | Macro-F1 `>= 0.88`, Effort R² `>= 0.85`, valid probabilities summing to `1.0`, deterministic feature ordering |
| **L3: Real MCP Protocol Integration** | Spawn `mcp_server/server.py` over `stdio_client`, `list_tools()`, `call_tool()` across all 5 tools | `tests/test_mcp_protocol.py` | Exactly 5 MCP tools discovered with JSON schemas; all 5 callable end-to-end over JSON-RPC stdio |
| **L4: RAG & Persistence Security** | ChromaDB retrieval relevance + HITL refusal + SHA-256 ledger tamper detection | `tests/test_rag_store.py`<br>`tests/test_hitl_and_ledger.py` | Top-1 RAG hit returns matching SAP Note; unapproved transport fails closed; manual SQLite row mutation fails `verify_chain()` |
| **L5: FastAPI & SSE Streaming** | REST contracts, CORS, SSE event sequence, approval/rejection workflow | `tests/test_api_sse.py` | SSE emits `mcp_discovery`, `tool_call`, `ml_prediction`, `diff_ready`, `awaiting_approval`, `completed`; `200` on valid approval, `403`/`409` on invalid token |
| **L6: Frontend & Live E2E** | TypeScript `tsc --noEmit`, `next build`, and real headless Chrome browser walkthrough on `:3002` | Browser E2E Verification | Zero console/network errors; ROI metrics update, diff renders, ML chart displays, 1-click HITL approval updates SHA-256 Audit Ledger |

---

## 2. DevSecOps Pipeline (`.github/workflows/ci.yml`)

Every commit / build runs:
1. **Static Lint & Formatting:** `ruff check .`
2. **Static Type Safety:** `mypy backend mcp_server ml` and `npx tsc --noEmit`
3. **Dependency Vulnerability Audit:** `pip-audit -r requirements.txt` (reporting any CVEs cleanly)
4. **Automated Test Suite:** `pytest -v --tb=short`
5. **Production Build Verification:** `npm run build` in `frontend/`
6. **Secret & Hygiene Check:** Verify `.env` is untracked and no secret patterns exist in source files.
