"""Route-guard tests (auth/internal failures short-circuit before any DB access)."""

from fastapi.testclient import TestClient

from rag_service.main import app

client = TestClient(app)


def test_kb_counts_requires_internal_key() -> None:
    # Internal aggregator endpoint — no X-Internal-Key → 401.
    resp = client.get("/internal/kb-counts")
    assert resp.status_code == 401


def test_documents_require_admin() -> None:
    resp = client.get("/documents")
    assert resp.status_code == 401
