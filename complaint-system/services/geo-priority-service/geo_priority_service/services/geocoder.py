"""Reverse geocoding via Nominatim (FR-11), with throttle + Redis cache + fallback."""

from __future__ import annotations

import asyncio
import logging
import time

import httpx

from cs_common.errors import ValidationAppError

from ..config import get_settings
from . import cache

logger = logging.getLogger("cs.geo")
settings = get_settings()

# Module-level throttle so we never exceed Nominatim's ~1 request/second policy.
_throttle_lock = asyncio.Lock()
_last_call = 0.0


def _validate(lat: float, lng: float) -> None:
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
        raise ValidationAppError("Coordinates out of range.")


async def _throttle() -> None:
    global _last_call
    async with _throttle_lock:
        wait = settings.geo_min_interval_seconds - (time.monotonic() - _last_call)
        if wait > 0:
            await asyncio.sleep(wait)
        _last_call = time.monotonic()


def _has_arabic_script(value: str) -> bool:
    return any("\u0600" <= ch <= "\u06FF" for ch in value)


def _short_address(data: dict) -> str | None:
    addr = data.get("address") or {}
    parts = [
        addr.get("house_number"),
        addr.get("road") or addr.get("pedestrian") or addr.get("residential"),
        addr.get("neighbourhood") or addr.get("quarter") or addr.get("hamlet") or addr.get("village"),
        addr.get("suburb") or addr.get("city_district"),
        addr.get("city") or addr.get("town") or addr.get("county"),
        addr.get("state"),
    ]
    pieces = [p for p in parts if p]
    # De-duplicate while preserving order.
    seen, ordered = set(), []
    for p in pieces:
        if p not in seen:
            seen.add(p)
            ordered.append(p)
    return ", ".join(ordered) or data.get("display_name")


async def reverse_geocode(lat: float, lng: float) -> dict:
    """Return {lat,lng,address,display_name,source}. `address` is None if unavailable."""
    _validate(lat, lng)
    key = cache.make_key(lat, lng)

    cached = await cache.get_cached(settings.redis_url, key)
    if cached is not None:
        return {**cached, "source": "cache"}

    await _throttle()
    try:
        async with httpx.AsyncClient(
            timeout=settings.geo_request_timeout,
            headers={"User-Agent": settings.geo_user_agent, "Accept-Language": "en"},
        ) as client:
            resp = await client.get(
                f"{settings.nominatim_base_url}/reverse",
                params={"format": "jsonv2", "lat": lat, "lon": lng, "addressdetails": 1, "accept-language": "en"},
            )
            if resp.status_code == 200:
                data = resp.json()
                display = data.get("display_name")
                short = _short_address(data)
                # Prefer the full formatted label (same detail level as before, but in English when available).
                if display and not _has_arabic_script(display):
                    address = display
                elif short and not _has_arabic_script(short):
                    address = short
                else:
                    address = display or short
                result = {
                    "lat": lat, "lng": lng,
                    "address": address,
                    "display_name": display,
                    "source": "nominatim",
                }
                await cache.set_cached(settings.redis_url, key, result, settings.geo_cache_ttl)
                return result
            logger.info("nominatim_non_200 status=%s", resp.status_code)
    except Exception as exc:  # noqa: BLE001 - degrade to manual address
        logger.warning("reverse_geocode_failed lat=%s lng=%s error=%s", lat, lng, exc)

    return {"lat": lat, "lng": lng, "address": None, "display_name": None, "source": "unavailable"}


async def forward_geocode(query: str) -> dict:
    """Return {lat,lng,address,display_name,source} for a free-text address query."""
    cleaned = " ".join(query.strip().split())
    if len(cleaned) < 3:
        raise ValidationAppError("Address query is too short.")

    key = cache.make_fwd_key(cleaned)
    cached = await cache.get_cached(settings.redis_url, key)
    if cached is not None:
        return {**cached, "source": "cache"}

    await _throttle()
    try:
        async with httpx.AsyncClient(
            timeout=settings.geo_request_timeout,
            headers={"User-Agent": settings.geo_user_agent, "Accept-Language": "en"},
        ) as client:
            resp = await client.get(
                f"{settings.nominatim_base_url}/search",
                params={
                    "format": "jsonv2",
                    "q": cleaned,
                    "limit": 1,
                    "addressdetails": 1,
                    "accept-language": "en",
                    "countrycodes": "pk",
                    # Bias results toward Punjab / Lahore region.
                    "viewbox": "73.0,31.0,75.5,32.5",
                    "bounded": 0,
                },
            )
            if resp.status_code == 200:
                rows = resp.json()
                if rows:
                    data = rows[0]
                    lat = float(data["lat"])
                    lng = float(data["lon"])
                    display = data.get("display_name")
                    short = _short_address(data)
                    if display and not _has_arabic_script(display):
                        address = display
                    elif short and not _has_arabic_script(short):
                        address = short
                    else:
                        address = display or short
                    result = {
                        "lat": lat,
                        "lng": lng,
                        "address": address,
                        "display_name": display,
                        "source": "nominatim",
                    }
                    await cache.set_cached(settings.redis_url, key, result, settings.geo_cache_ttl)
                    return result
            logger.info("nominatim_search_non_200 status=%s", resp.status_code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("forward_geocode_failed query=%r error=%s", cleaned, exc)

    return {"lat": 0.0, "lng": 0.0, "address": None, "display_name": None, "source": "unavailable"}
