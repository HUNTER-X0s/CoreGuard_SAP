# CoreGuard SAP — 7-Phase SDLC Governance & Engineering Index

**Product:** CoreGuard SAP — Autonomous SAP Clean-Core Modernization, Basis Triage & Transformation Copilot  
**Workspace:** `z:\SAP` (100% independent codebase, isolated `.venv`, isolated ports `3002` / `8002`)  
**Audience:** SAP PartnerEdge US Leadership Technical Demo (S/4HANA Migrations, RISE with SAP, SAP BTP, Clean Core, ABAP Cloud, Basis Operations & Governed Enterprise AI)  
**SDLC Standard:** Full 7-Phase Production Engineering Lifecycle + DevSecOps + NIST AI RMF / OWASP LLM Top 10 Governance  

---

## 1. Engineering Pillars & 7-Phase SDLC Mapping

| SDLC Phase | Core Engineering Discipline | Primary Deliverables | Gate Criteria |
|---|---|---|---|
| **Phase 1: Planning** | Planning & Scoping | [01_PLANNING_AND_SCOPING.md](file:///z:/SAP/docs/01_PLANNING_AND_SCOPING.md) | Clear scope boundary, stakeholder ROI KPIs, port isolation (`3002`/`8002`), milestone schedule |
| **Phase 2: Requirement Analysis** | Functional, NFR & SAP Domain Research | [02_REQUIREMENTS_ANALYSIS.md](file:///z:/SAP/docs/02_REQUIREMENTS_ANALYSIS.md) | Complete FR/NFR catalog, S/4HANA Simplification Notes, Basis log taxonomy, Traceability Matrix |
| **Phase 3: Design** | Architecture, ML/MCP Design & Threat Modeling | [03_SYSTEM_ARCHITECTURE_AND_DESIGN.md](file:///z:/SAP/docs/03_SYSTEM_ARCHITECTURE_AND_DESIGN.md)<br>[04_THREAT_MODEL_AND_SECURITY_DESIGN.md](file:///z:/SAP/docs/04_THREAT_MODEL_AND_SECURITY_DESIGN.md) | Frozen MCP tool schemas, Confidence-Gated ReAct FSM, STRIDE + OWASP LLM + NIST AI RMF mitigations, SQLite SHA-256 audit schema |
| **Phase 4: Coding** | Implementation & Code Review | [05_IMPLEMENTATION_AND_CODE_REVIEW_STANDARDS.md](file:///z:/SAP/docs/05_IMPLEMENTATION_AND_CODE_REVIEW_STANDARDS.md)<br>Backend (`backend/`), MCP (`mcp_server/`), ML (`ml/`), Frontend (`frontend/`) | Typed Pydantic v2 & TypeScript contracts, 5 real FastMCP tools, trained LightGBM/Sklearn pipeline, ChromaDB vector index, ADRs |
| **Phase 5: Testing** | Automated Testing & DevSecOps | [06_TESTING_AND_DEVSECOPS_PLAN.md](file:///z:/SAP/docs/06_TESTING_AND_DEVSECOPS_PLAN.md)<br>Pytest suite (`tests/`), CI workflow (`.github/workflows/ci.yml`) | 100% passing unit/ML/MCP `stdio_client`/API/HITL security tests; clean `ruff`, `mypy`, `pip-audit`, `tsc`, `next build` |
| **Phase 6: Deployment** | Progressive Deployment & Release | [07_PROGRESSIVE_DEPLOYMENT_RUNBOOK.md](file:///z:/SAP/docs/07_PROGRESSIVE_DEPLOYMENT_RUNBOOK.md)<br>`START_COREGUARD.bat`, `STOP_COREGUARD.bat`, `docker-compose.yml` | Canary/shadow rollout plan, verified live servers on ports `8002` and `3002`, live browser E2E verification |
| **Phase 7: Maintenance** | Observability, Incident Response & Feedback | [08_OBSERVABILITY_INCIDENT_RESPONSE_AND_MAINTENANCE.md](file:///z:/SAP/docs/08_OBSERVABILITY_INCIDENT_RESPONSE_AND_MAINTENANCE.md)<br>[09_DEMO_WALKTHROUGH_SCRIPT.md](file:///z:/SAP/docs/09_DEMO_WALKTHROUGH_SCRIPT.md) | Live `/api/v1/metrics` & `/api/v1/health`, structured trace IDs, IR playbooks, model drift retraining loop, 2.5-min demo script |

---

## 2. Core Architectural Guarantees

1. **Real Model Context Protocol (MCP):** Uses the official `mcp` Python SDK (`FastMCP` server + `stdio_client` / `ClientSession` client) with dynamic `list_tools` discovery and typed `call_tool` execution — never hardcoded fake tool stubs.
2. **Deterministic First, ML Quantified, RAG Grounded, LLM Reasoned:** Every analysis combines deterministic AST/pattern scanning + a trained LightGBM/Scikit-Learn predictive risk & remediation-effort model + ChromaDB vector search over curated SAP Simplification Items & Basis runbooks + confidence-gated ReAct reasoning.
3. **Strict Human-in-the-Loop (HITL) Governance:** `stage_governed_transport` is a privilege-separated write tool that refuses execution unless a human explicitly approves the staged remediation token (`approval_state == "APPROVED"`), persisting an immutable SQLite transport record chained with SHA-256 integrity hashes.
4. **Zero-Conflict Live Runtime:** Backend runs on `127.0.0.1:8002`; Next.js 14 Command Center UI runs on `127.0.0.1:3002`. Works immediately out-of-the-box with local Ollama (`llama3` + `nomic-embed-text` / ONNX embeddings) and seamlessly upgrades when `GROQ_API_KEY` or `GEMINI_API_KEY` is provided.
