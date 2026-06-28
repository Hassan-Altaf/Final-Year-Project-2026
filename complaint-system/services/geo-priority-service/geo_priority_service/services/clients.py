"""Internal client for complaint-service (geo reads complaints + flags cluster
members). All calls use the shared internal key and target the service directly."""

from __future__ import annotations

import logging
from datetime import datetime

import httpx

from cs_common.constants import SERVICES, service_base_url

from ..config import get_settings

logger = logging.getLogger("cs.geo.clients")

settings = get_settings()
_COMPLAINT_URL = service_base_url(SERVICES["complaint-service"])
_HEADERS = {"X-Internal-Key": settings.internal_api_key}


async def get_complaint(complaint_id: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(f"{_COMPLAINT_URL}/internal/complaints/{complaint_id}", headers=_HEADERS)
            if resp.status_code == 200:
                return resp.json()
            logger.info("get_complaint non-200 id=%s status=%s", complaint_id, resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_complaint_failed id=%s error=%s", complaint_id, exc)
    return None


async def nearby(
    *,
    org_id: int,
    lat: float,
    lng: float,
    radius_m: float,
    type: str | None = None,
    open_only: bool = False,
    since: datetime | None = None,
    exclude_id: str | None = None,
) -> list[dict]:
    params: dict = {"org_id": org_id, "lat": lat, "lng": lng, "radius_m": radius_m, "open_only": open_only}
    if type is not None:
        params["type"] = type
    if since is not None:
        params["since"] = since.isoformat()
    if exclude_id is not None:
        params["exclude_id"] = exclude_id
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{_COMPLAINT_URL}/internal/nearby", params=params, headers=_HEADERS)
            if resp.status_code == 200:
                return resp.json()
            logger.info("nearby non-200 status=%s", resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("nearby_failed error=%s", exc)
    return []


async def set_cluster(complaint_id: str, *, cluster_flag: bool, priority: str | None) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.patch(
                f"{_COMPLAINT_URL}/internal/complaints/{complaint_id}/cluster",
                json={"cluster_flag": cluster_flag, "priority": priority},
                headers=_HEADERS,
            )
            if resp.status_code == 200:
                return resp.json()
            logger.info("set_cluster non-200 id=%s status=%s", complaint_id, resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("set_cluster_failed id=%s error=%s", complaint_id, exc)
    return None
