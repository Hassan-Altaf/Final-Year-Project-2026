"""Internal service-to-service HTTP clients (auth + rag), authorized via the
shared internal key. All calls are best-effort where the conversation can degrade.
"""

from __future__ import annotations

import logging

import httpx

from cs_common.constants import SERVICES, service_base_url

from ..config import get_settings

logger = logging.getLogger("cs.conversation.clients")

settings = get_settings()
_AUTH_URL = service_base_url(SERVICES["auth-service"])
_RAG_URL = service_base_url(SERVICES["rag-service"])
_COMPLAINT_URL = service_base_url(SERVICES["complaint-service"])
_GEO_URL = service_base_url(SERVICES["geo-priority-service"])
_HEADERS = {"X-Internal-Key": settings.internal_api_key}

_orgs_cache: list[dict] | None = None


async def list_organizations() -> list[dict]:
    """Organizations (from auth-service), cached for the process lifetime."""
    global _orgs_cache
    if _orgs_cache is not None:
        return _orgs_cache
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{_AUTH_URL}/organizations", headers=_HEADERS)
            resp.raise_for_status()
            _orgs_cache = resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("list_organizations_failed error=%s", exc)
        return []
    return _orgs_cache


async def get_organization(org_id: int) -> dict | None:
    for org in await list_organizations():
        if org.get("id") == org_id:
            return org
    return None


async def retrieve_schema(
    org_id: int, query: str, complaint_type: str | None = None, top_k: int = 3
) -> dict | None:
    """Pull the STRUCTURED retrieval result from rag-service (matches + field
    schemas). Returns None on any failure so the engine can fall back to its
    built-in catalog (FR-07, with graceful degradation)."""
    try:
        payload: dict = {"org_id": org_id, "query": query, "top_k": top_k}
        if complaint_type:
            payload["complaint_type"] = complaint_type
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(f"{_RAG_URL}/retrieve", json=payload, headers=_HEADERS)
            if resp.status_code == 200:
                return resp.json()
            logger.info("retrieve_schema non-200 status=%s", resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("retrieve_schema_failed error=%s", exc)
    return None


async def create_complaint(payload: dict) -> dict:
    """Create the complaint via complaint-service (direct, internal). Raises on failure."""
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(f"{_COMPLAINT_URL}/complaints", json=payload, headers=_HEADERS)
        resp.raise_for_status()
        return resp.json()


async def reverse_geocode(lat: float, lng: float) -> dict | None:
    """Resolve coordinates to an address via geo-service. Returns None on failure."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.post(f"{_GEO_URL}/reverse-geocode", json={"lat": lat, "lng": lng})
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("reverse_geocode_failed error=%s", exc)
    return None


async def check_duplicate(org_id: int, complaint_type: str, lat: float, lng: float) -> dict | None:
    """Ask geo-service if a same-type, still-open complaint already exists nearby (FR-13).
    Returns the result dict, or None on failure (so submission is never blocked)."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.post(
                f"{_GEO_URL}/check-duplicate",
                json={"org_id": org_id, "type": complaint_type, "lat": lat, "lng": lng},
                headers=_HEADERS,
            )
            if resp.status_code == 200:
                return resp.json()
            logger.info("check_duplicate non-200 status=%s", resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("check_duplicate_failed error=%s", exc)
    return None


async def subscribe_complaint(complaint_id: str, phone: str, name: str | None = None) -> bool:
    """Subscribe a citizen to an existing complaint's updates (the duplicate path)."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.post(
                f"{_COMPLAINT_URL}/internal/complaints/{complaint_id}/subscribers",
                json={"phone": phone, "name": name},
                headers=_HEADERS,
            )
            return resp.status_code == 200
    except Exception as exc:  # noqa: BLE001
        logger.warning("subscribe_complaint_failed id=%s error=%s", complaint_id, exc)
        return False
