"""Route tests that don't require a database (auth failures short-circuit before DB)."""

from fastapi.testclient import TestClient

from auth_service.main import app

client = TestClient(app)


def test_me_requires_authentication() -> None:
    resp = client.get("/me")
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["error"]["code"] == "unauthorized"


def test_me_rejects_garbage_token() -> None:
    resp = client.get("/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert resp.status_code == 401


def test_login_validates_body() -> None:
    resp = client.post("/login", json={"email": "not-an-email"})
    assert resp.status_code == 422


def test_admin_logs_requires_authentication() -> None:
    # The admin-action audit log (FR-30) is admin-only.
    resp = client.get("/admin-logs")
    assert resp.status_code == 401
