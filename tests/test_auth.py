from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_auth_login_me_register_and_logout_lifecycle() -> None:
    app = create_app()
    with TestClient(app) as client:
        # Protected endpoints require authentication
        assert client.get("/api/v1/presets").status_code == 401
        assert client.get("/api/v1/ledger").status_code == 401
        assert client.get("/api/v1/auth/me").status_code == 401
        assert (
            client.post(
                "/api/v1/transports/approve",
                json={"approval_token": "HITL-12345678", "approved_by": "Spoof", "human_approved": True},
            ).status_code
            == 401
        )

        # Invalid password rejected
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "anurag@coreguard.io", "password": "wrong-password"},
        )
        assert bad.status_code == 401

        # Valid seeded workspace account logs in cleanly
        good = client.post(
            "/api/v1/auth/login",
            json={"email": "anurag@coreguard.io", "password": "CoreGuard#2026"},
        )
        assert good.status_code == 200
        token = good.json()["access_token"]
        assert token.startswith("cg_sess_")
        assert good.json()["user"]["role"] == "Lead Architect"

        headers = {"Authorization": f"Bearer {token}"}
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "anurag@coreguard.io"

        # Guidance library returns curated SAP Notes
        guidance = client.get("/api/v1/guidance", headers=headers)
        assert guidance.status_code == 200
        assert len(guidance.json()) >= 9

        # Register new reviewer account & verify duplicate blocked
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "reviewer@example.com",
                "full_name": "Jordan Patel",
                "password": "Review#2026",
                "department": "Audit",
            },
        )
        assert reg.status_code == 200
        dup = client.post(
            "/api/v1/auth/register",
            json={
                "email": "reviewer@example.com",
                "full_name": "Jordan Patel",
                "password": "Review#2026",
            },
        )
        assert dup.status_code == 409

        # Logout revokes session server-side
        assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
