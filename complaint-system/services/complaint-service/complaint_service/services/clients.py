"""Internal client for organization data (name/short_name/logo) from auth-service."""

from __future__ import annotations

import logging

import httpx

from cs_common.constants import SERVICES, service_base_url

from ..config import get_settings

logger = logging.getLogger("cs.complaint.clients")

settings = get_settings()
_AUTH_URL = service_base_url(SERVICES["auth-service"])
_GEO_URL = service_base_url(SERVICES["geo-priority-service"])
_NOTIFICATION_URL = service_base_url(SERVICES["notification-service"])
_RAG_URL = service_base_url(SERVICES["rag-service"])
_HEADERS = {"X-Internal-Key": settings.internal_api_key}

_orgs_cache: dict[int, dict] | None = None


async def _load_orgs() -> dict[int, dict]:
    global _orgs_cache
    if _orgs_cache is not None:
        return _orgs_cache
    async with httpx.AsyncClient(timeout=5) as client:
        resp = await client.get(f"{_AUTH_URL}/organizations", headers=_HEADERS)
        resp.raise_for_status()
        _orgs_cache = {o["id"]: o for o in resp.json()}
    return _orgs_cache


async def get_organization(org_id: int) -> dict | None:
    try:
        return (await _load_orgs()).get(org_id)
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_organization_failed org_id=%s error=%s", org_id, exc)
        return None


async def list_organizations() -> list[dict]:
    try:
        return list((await _load_orgs()).values())
    except Exception as exc:  # noqa: BLE001
        logger.warning("list_organizations_failed error=%s", exc)
        return []


async def get_kb_counts() -> dict[int, int]:
    """KB document counts per org from rag-service (best-effort; {} on failure)."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(f"{_RAG_URL}/internal/kb-counts", headers=_HEADERS)
            if resp.status_code == 200:
                return {int(k): int(v) for k, v in resp.json().items()}
    except Exception as exc:  # noqa: BLE001
        logger.info("get_kb_counts_skipped error=%s", exc)
    return {}


async def get_field_teams(org_id: int) -> list[dict]:
    """FIELD_TEAM users of an organization (from auth-service), for assignment."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(
                f"{_AUTH_URL}/internal/field-teams", params={"org_id": org_id}, headers=_HEADERS
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_field_teams_failed org_id=%s error=%s", org_id, exc)
    return []


async def request_cluster_detection(complaint_id: str) -> None:
    """Ask geo-priority-service to run cluster detection for a new complaint.

    Best-effort and direct (no broker required): a failure here never affects the
    complaint, which is already committed. The Redis subscriber is the alternate path.
    """
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            await client.post(
                f"{_GEO_URL}/detect-cluster", json={"complaint_id": complaint_id}, headers=_HEADERS
            )
    except Exception as exc:  # noqa: BLE001
        logger.info("cluster_detection_request_skipped id=%s error=%s", complaint_id, exc)


async def notify(payload: dict) -> None:
    """Best-effort direct delivery of a domain event to notification-service, so
    notifications work even when no Redis broker is running. Deduped by event_id
    against the Redis consumer, so the message is sent exactly once either way."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            await client.post(f"{_NOTIFICATION_URL}/internal/notify", json=payload, headers=_HEADERS)
    except Exception as exc:  # noqa: BLE001
        logger.info("notify_request_skipped event=%s error=%s", payload.get("event"), exc)
