# Phase 4 — Implementation & Code Review Standards: CoreGuard SAP

**Document ID:** CG-SDLC-05  
**Version:** 1.0.0  

---

## 1. Architecture Decision Records (ADRs)

### ADR-001: Real `mcp` Python SDK (`FastMCP` + `stdio_client`) over Direct Python Imports
- **Decision:** Run the 5 SAP tools inside an official `FastMCP` server subprocess (`mcp_server/server.py`) invoked by the backend via `mcp.ClientSession` and `stdio_client`.
- **Rationale:** Guarantees genuine MCP protocol framing, dynamic `list_tools()` JSON-schema discovery, and clean privilege isolation for `stage_governed_transport`.
- **Consequence:** Slight IPC overhead (~50–150 ms per MCP session), mitigated by batching discovery + tool calls inside a single async context manager per analysis run.

### ADR-002: Dual LightGBM + Scikit-Learn Risk & Effort Pipeline with Holdout Calibration
- **Decision:** Train both a 4-class `LGBMClassifier` (risk tier) and `LGBMRegressor` (remediation hours) wrapped with `StandardScaler` / clean feature schemas and saved via `joblib` alongside `metrics.json`.
- **Rationale:** Delivers genuine quantitative ML predictions + fast `<10 ms` inference + interpretable feature importances without heavy GPU overhead.

### ADR-003: Deterministic Offline-Capable Embeddings in ChromaDB
- **Decision:** Implement a custom deterministic dense `EmbeddingFunction` (combining character n-gram + SAP-token hashing normalized to unit L2 vectors, optionally enriched when local `nomic-embed-text` is selected) for ChromaDB.
- **Rationale:** Avoids runtime downloads of 400 MB HuggingFace models during live demos or air-gapped consulting workshops while preserving accurate SAP Note & table-name semantic + lexical retrieval.

### ADR-004: Multi-Provider LLM Cascade with Deterministic Grounded Fallback
- **Decision:** Support `GROQ_API_KEY` -> `GEMINI_API_KEY` -> local `Ollama (llama3)` -> Deterministic Grounded ABAP/Basis Synthesizer.
- **Rationale:** Ensures Monday's live demo and tonight's video recording NEVER fail due to missing keys, Wi-Fi drops, or rate limits, while using real LLM reasoning when available.

### ADR-005: Port Isolation (`8002` Backend, `3002` Frontend)
- **Decision:** Bind FastAPI to `127.0.0.1:8002` and Next.js 14 to `127.0.0.1:3002`.
- **Rationale:** Completely avoids conflict with existing services running on `3000` and `8001`.

---

## 2. Engineering & Code Quality Standards

- **Python (`3.12`):**
  - Type annotations required on all public functions and Pydantic v2 models (`mypy` strict-compatible).
  - Format & lint enforced by `ruff` (`line-length = 100`, `E`, `F`, `I`, `B`, `UP`, `S` security checks).
  - Never use `eval()`, `exec()`, `pickle.loads()` on untrusted input, or shell string interpolation (`subprocess` uses explicit argument lists only).
  - All SQLite queries use parameterized placeholders (`?`).
- **TypeScript / Next.js 14:**
  - `strict: true` in `tsconfig.json`; zero `any` types in API/SSE payloads.
  - All API calls routed cleanly through typed `frontend/src/lib/api.ts` using `NEXT_PUBLIC_API_BASE_URL` defaulting to `http://127.0.0.1:8002`.
  - Responsive layout tested at desktop `1440x900` and `1280x800` for crisp 1080p demo recording.

---

## 3. Code Review Checklist (Self-Audit Gate Before Phase 5)
1. Are all 5 MCP tools discovered dynamically via `list_tools()` and executed via `call_tool()`?
2. Does `stage_governed_transport` fail closed when `human_approved=False` or when given an invalid/already-used `approval_token`?
3. Does the ML model load real `.joblib` artifacts trained by `ml/train_models.py`, never hardcoded mock numbers?
4. Does ChromaDB persist and return real S/4HANA Simplification Items & Basis runbooks with SAP Note IDs?
5. Does the verification pass re-scan modernized code to calculate the true `After` Clean-Core Score?
6. Is every secret masked from API responses and logs?
