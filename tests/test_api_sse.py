from __future__ import annotations

import json

from fastapi.testclient import TestClient

from backend.app.main import create_app


def _login_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "anurag@coreguard.io", "password": "CoreGuard#2026"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_presets_mcp_and_sse_to_hitl_approval_flow() -> None:
    app = create_app()
    with TestClient(app) as client:
        # Health endpoint never exposes secrets
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        h_json = health.json()
        assert h_json["status"] == "healthy"
        assert h_json["ml_models_loaded"] is True
        assert h_json["rag_documents_indexed"] >= 9
        assert "groq_api_key" not in json.dumps(h_json).lower()

        headers = _login_headers(client)

        # Presets endpoint
        presets = client.get("/api/v1/presets", headers=headers).json()
        assert len(presets) == 4
        sd_preset = presets[0]

        # Dynamic MCP tools endpoint
        mcp_resp = client.get("/api/v1/mcp/tools")
        assert mcp_resp.status_code == 200
        assert mcp_resp.json()["tool_count"] == 5

        # Stream SSE analysis
        with client.stream(
            "POST",
            "/api/v1/analyze/stream",
            headers=headers,
            json={
                "scenario_id": sd_preset["id"],
                "scenario_title": sd_preset["title"],
                "artifact_type": sd_preset["artifact_type"],
                "abap_code": sd_preset["abap_code"],
                "basis_logs": sd_preset["basis_logs"],
                "target_package": "ZCLEAN_CORE_MOD",
            },
        ) as resp:
            assert resp.status_code == 200
            raw_stream = "".join(resp.iter_text())

        assert "event: mcp_discovery" in raw_stream
        assert "event: ml_prediction" in raw_stream
        assert "event: diff_ready" in raw_stream
        assert "event: awaiting_approval" in raw_stream
        assert "event: completed" in raw_stream

        # Extract approval_token from awaiting_approval SSE chunk
        approval_token = None
        for block in raw_stream.replace("\r\n", "\n").split("\n\n"):
            if "event: awaiting_approval" in block:
                for line in block.split("\n"):
                    if line.startswith("data:"):
                        payload = json.loads(line[5:].strip())
                        approval_token = payload["approval_token"]
                        break
        assert approval_token is not None

        # Reject unapproved attempt (403)
        denied = client.post(
            "/api/v1/transports/approve",
            headers=headers,
            json={
                "approval_token": approval_token,
                "approved_by": "BypassBot",
                "target_package": "ZCLEAN_CORE_MOD",
                "human_approved": False,
                "decision": "APPROVE",
            },
        )
        assert denied.status_code == 403

        # Approve via authenticated session — server binds identity to signed-in user (ignores spoofed name)
        approved = client.post(
            "/api/v1/transports/approve",
            headers=headers,
            json={
                "approval_token": approval_token,
                "approved_by": "Spoofed Name",
                "target_package": "ZCLEAN_CORE_MOD",
                "human_approved": True,
                "decision": "APPROVE",
                "notes": "Verified Level A refactoring",
            },
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "STAGED"
        assert approved.json()["approved_by"] == "Anurag Sharma (Lead Architect)"

        # Verify SQLite ledger & chain integrity
        ledger = client.get("/api/v1/ledger", headers=headers).json()
        assert len(ledger) == 1
        assert ledger[0]["approved_by"] == "Anurag Sharma (Lead Architect)"

        verify = client.get("/api/v1/ledger/verify", headers=headers).json()
        assert verify["valid"] is True
        assert verify["total_entries"] == 1
        assert verify["checked_at"] != ""


def test_empty_payload_returns_422() -> None:
    app = create_app()
    with TestClient(app) as client:
        headers = _login_headers(client)
        resp = client.post(
            "/api/v1/analyze/stream",
            headers=headers,
            json={"abap_code": "   ", "basis_logs": ""},
        )
        assert resp.status_code == 422
