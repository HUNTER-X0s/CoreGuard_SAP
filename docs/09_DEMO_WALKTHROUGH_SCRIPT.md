# CoreGuard SAP — 2.5-Minute Voice-Narrated Executive Demo Script

**Format:** 1080p Screen Recording & Live Monday 11:00 AM Technical Demo  
**Target Duration:** ~2 minutes 30 seconds (~365 spoken words at a calm, executive pace)  
**App URL:** `http://127.0.0.1:3002` (Backend API on `http://127.0.0.1:8002`)

---

## Spoken Script & On-Screen Cues

### [0:00 – 0:25] Executive Framing & Governance Promise
> "Good morning everyone. What you're looking at is **CoreGuard SAP**—an autonomous, confidence-gated Clean-Core modernization and SAP Basis triage copilot built for S/4HANA and RISE with SAP transformation teams.
>
> Most AI code assistants fail enterprise SAP reviews for two reasons: they hallucinate unreleased APIs, and they lack operational guardrails. CoreGuard solves both by combining deterministic ABAP/SQL static analysis, a trained LightGBM risk model, ChromaDB RAG over SAP Simplification Notes, real Model Context Protocol tooling, and a strict Human-in-the-Loop transport gate."

*(Cursor cue: Sweep briefly across the **Top Executive ROI Bar** and the **MCP: 5 Tools (stdio)** status pill in the header.)*

---

### [0:25 – 1:05] Live MCP Discovery & SD Pricing Modernization (Preset 1)
> "Let's take a classic ECC Order-to-Cash report (`ZSD_PRICING_AUDIT`) that selects `*` from `KONV` and `VBUK`, runs nested `SELECT`s inside a `LOOP`, accesses `SY-DATUM`, and invokes an unreleased BAPI.
>
> When I click **Run CoreGuard Agent**, watch the right-hand trace panel. First, our FastAPI agent connects over `stdio` to a real `FastMCP` server and dynamically runs `list_tools()` to discover five structured tools. It executes deterministic scanning, passes twelve static and telemetry features into our LightGBM model—trained to `93.06%` holdout accuracy—queries ChromaDB for SAP Notes `2220005` and `2198647`, drafts the ABAP Cloud fix, and runs a secondary verification scan."

*(Action: Select Preset 1 -> click **Run CoreGuard Agent** -> point to the live SSE trace on the right.)*

---

### [1:05 – 1:40] Side-by-Side Diff & ML Feature Attribution
> "Look at the **Executive ROI Bar**: our Clean-Core Score jumped from **Level D** up to **Level A**, alongside estimated manual hours saved and our Risk Tier.
>
> In the **Side-by-Side Diff**, legacy ECC code is on the left with violation lines flagged, and on the right we have upgrade-safe ABAP Cloud code using C1-released `I_SalesDocument` and `I_BillingDocumentItemPrcgElmnt`, set-based `JOIN`s, `CL_ABAP_CONTEXT_INFO`, RAP EML `MODIFY ENTITIES OF I_SalesOrderTP`, and explicit `AUTHORITY-CHECK`.
>
> Switching to the **ML Feature Attribution** tab shows leadership *why* LightGBM assigned this risk tier and effort estimate—complete with class probabilities and holdout validation metrics."

*(Action: Point to Side-by-Side Diff & SAP Notes -> click **ML Feature Attribution** tab.)*

---

### [1:40 – 2:05] SAP Basis Crash Cascade Triage (Preset 3)
> "CoreGuard also accelerates P1 Basis operations. Selecting **SAP Basis P1 Crash Cascade** loads an `ST22` `TSV_TNEW_PAGE_ALLOC_FAILED` short dump, `SM21` `R68`/`BY4`/`EA1` events, and a `dev_w0` `ENQHISOVR` lock table overflow tied to `ZMM_STOCK_SYNC`.
>
> In the **Basis Crash Triage** tab, CoreGuard reconstructs the full root-cause chain and pairs immediate `RZ10` and `ENSA2` Basis mitigations with a permanent `I_MaterialDocumentItem` `PACKAGE SIZE 1000` code fix."

*(Action: Click Preset 3 -> **Run CoreGuard Agent** -> show **Basis Crash Triage** tab.)*

---

### [2:05 – 2:30] Confidence Gate, HITL Approval & SHA-256 Audit Ledger
> "Finally, notice the **Human-in-the-Loop Safety Gate**. Even when confidence clears our `0.75` threshold, `stage_governed_transport` is cryptographically locked on the server until a human signs off.
>
> I enter my architect sign-off and click **Approve & Stage Transport**. Only now does the MCP write tool persist a governed `SAPK900` transport record into SQLite, sealed in a chained **SHA-256** ledger—and clicking **Verify SHA-256 Chain** proves zero tampering across the entire audit trail. That's enterprise-ready SAP transformation with full governance."

*(Action: Click **Approve & Stage Transport** -> point to the new SQLite ledger row -> click **Verify SHA-256 Chain**.)*
