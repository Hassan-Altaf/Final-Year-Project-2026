"""Internal clients: read complaints (overdue/subscribers) + escalate, and look up
officers from auth-service. All direct localhost calls with the shared internal key."""

from __future__ import annotations

import logging

import httpx

from cs_common.constants import SERVICES, service_base_url

from ..config import get_settings

logger = logging.getLogger("cs.notification.clients")

settings = get_settings()
_COMPLAINT_URL = service_base_url(SERVICES["complaint-service"])
_AUTH_URL = service_base_url(SERVICES["auth-service"])
_HEADERS = {"X-Internal-Key": settings.internal_api_key}


async def list_overdue() -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{_COMPLAINT_URL}/internal/overdue", headers=_HEADERS)
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("list_overdue_failed error=%s", exc)
    return []


async def escalate(complaint_id: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{_COMPLAINT_URL}/internal/complaints/{complaint_id}/escalate", headers=_HEADERS
            )
            if resp.status_code == 200:
                return resp.json()
            logger.info("escalate non-200 id=%s status=%s", complaint_id, resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("escalate_failed id=%s error=%s", complaint_id, exc)
    return None


async def get_subscribers(complaint_id: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(
                f"{_COMPLAINT_URL}/internal/complaints/{complaint_id}/subscribers", headers=_HEADERS
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_subscribers_failed id=%s error=%s", complaint_id, exc)
    return []


async def get_officers(org_id: int) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(
                f"{_AUTH_URL}/internal/officers", params={"org_id": org_id}, headers=_HEADERS
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_officers_failed org_id=%s error=%s", org_id, exc)
    return []
