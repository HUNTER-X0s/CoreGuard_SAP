# Phase 6 — Progressive Deployment Runbook: CoreGuard SAP

**Document ID:** CG-SDLC-07  
**Version:** 1.0.0  

---

## 1. Progressive Deployment Topology

CoreGuard SAP follows a 4-stage progressive delivery pipeline before customer S/4HANA rollout:

```mermaid
flowchart LR
    S1["Stage 1: Isolated Local Dev (:8002 / :3002)"] --> S2["Stage 2: Shadow Evaluation (Read-Only ATC Comparison)"]
    S2 --> S3["Stage 3: Canary Practice Pilot (1 RISE Squad + Mandatory HITL)"]
    S3 --> S4["Stage 4: SAP BTP / Container Production (Cloud Foundry / Kyma)"]
```

| Stage | Objective | Entry Gate | Rollback Trigger |
|---|---|---|---|
| **Stage 1: Local Dev / Demo** | Independent runtime on `127.0.0.1:8002` & `127.0.0.1:3002` | Pytest + `next build` green; ML artifacts & ChromaDB seeded | Kill ports `8002`/`3002` via `STOP_COREGUARD.bat` |
| **Stage 2: Shadow Mode** | Run CoreGuard scan alongside classic SAP ATC without blocking transports | Agreement `>= 90%` on P1/P2 findings over 50 benchmark Z-programs | Toggle `COREGUARD_MODE=shadow` |
| **Stage 3: Canary Pilot** | Enable HITL staging into SQLite / SolMan ChaRM queue for 1 delivery pod | Confidence gate `>= 0.75`, zero SHA-256 ledger mismatches | Toggle `COREGUARD_HITL_STRICT=true`, revert to read-only |
| **Stage 4: Production BTP** | Containerized deployment (`docker-compose.yml` / BTP Kyma) with OIDC SSO | Security audit sign-off + load test `p95 < 2.5s` | Blue/green traffic shift back to prior revision |

---

## 2. Local Operations Runbook (Windows)

### Prerequisites
- Python `3.12+` (use `python -m pip` inside `.venv`, avoiding global `pip.exe` wrappers if App Control restricts `.exe` shims).
- Node.js `20+` / `24+` and `npm`.
- Optional: Ollama running on `127.0.0.1:11434` (`llama3:latest`), or `.env` with `GROQ_API_KEY` / `GEMINI_API_KEY`.

### One-Click Start & Stop
- **Start:** `START_COREGUARD.bat` (launches FastAPI backend on `http://127.0.0.1:8002` and Next.js frontend on `http://127.0.0.1:3002`).
- **Stop:** `STOP_COREGUARD.bat` (cleanly terminates processes bound to ports `8002` and `3002`, leaving ports `3000`, `8001`, and `11434` untouched).

### Post-Start Smoke Checks
1. `GET http://127.0.0.1:8002/api/v1/health` -> HTTP `200`, `status == "healthy"`, `ml_models_loaded == true`, `ledger_integrity_ok == true`.
2. `GET http://127.0.0.1:8002/api/v1/mcp/tools` -> HTTP `200`, returns all 5 MCP tools discovered via `stdio_client`.
3. Open `http://127.0.0.1:3002` -> Executive ROI Bar, Presets, Diff Viewer, ML Chart, HITL Gate, Audit Ledger, and MCP Trace panel render cleanly.
