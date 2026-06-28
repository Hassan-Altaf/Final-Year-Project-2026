"""Route guard tests (no DB needed — auth fails before any DB access)."""

from fastapi.testclient import TestClient

from complaint_service.main import app

client = TestClient(app)

VALID_BODY = {
    "org_id": 1,
    "type": "power_failure",
    "description": "No power.",
    "citizen": {"name": "Ab", "phone": "0300000"},
}


def test_create_requires_internal_key() -> None:
    resp = client.post("/complaints", json=VALID_BODY)  # no X-Internal-Key
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"


def test_list_requires_authenticated_staff() -> None:
    resp = client.get("/list")  # no gateway identity headers
    assert resp.status_code == 401


def test_stats_requires_authenticated_staff() -> None:
    resp = client.get("/stats")
    assert resp.status_code == 401


def test_assign_requires_auth() -> None:
    resp = client.post("/LESCO-2026-00001/assign", json={"team_id": 1})
    assert resp.status_code == 401


def test_photo_requires_auth() -> None:
    # Photo evidence is RBAC-gated (officer same-org / admin), unlike the public PDF.
    resp = client.get("/LESCO-2026-00001/photo")
    assert resp.status_code == 401


def test_admin_overview_requires_auth() -> None:
    assert client.get("/admin/overview").status_code == 401


def test_admin_overview_forbidden_for_officer() -> None:
    # Cross-org overview is admin-only (an officer must get 403).
    resp = client.get(
        "/admin/overview",
        headers={"X-User-Id": "1", "X-User-Role": "AUTHORITY_OFFICER", "X-User-Org": "2"},
    )
    assert resp.status_code == 403


def test_pdf_requires_token_or_staff() -> None:
    # The PII-bearing PDF is no longer reachable by complaint id alone (privacy fix).
    resp = client.get("/LESCO-2026-00001/pdf")  # no token, no identity
    assert resp.status_code == 403


def test_analytics_requires_auth() -> None:
    assert client.get("/analytics").status_code == 401


def test_status_update_requires_auth() -> None:
    # Route is /{complaint_id}/status (the gateway strips the /api/complaints prefix).
    resp = client.patch("/LESCO-2026-00001/status", json={"to_status": "Assigned"})
    assert resp.status_code == 401
