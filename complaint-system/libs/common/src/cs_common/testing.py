"""Small reusable test helpers so each service's tests stay DRY."""

from __future__ import annotations


def assert_health_endpoint(app) -> None:
    """Assert that ``GET /health`` on the given app returns a healthy payload."""
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "ok"
        assert "service" in body
        assert "version" in body
