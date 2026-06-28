"""Best-effort Redis cache for reverse-geocode results (graceful if Redis is down)."""

from __future__ import annotations

import json
import logging

logger = logging.getLogger("cs.geo.cache")


def make_key(lat: float, lng: float) -> str:
    # ~11 m precision is plenty for an address lookup and improves cache hits.
    return f"geo:revgeo:en:v3:{lat:.5f},{lng:.5f}"


def make_fwd_key(query: str) -> str:
    normalized = " ".join(query.strip().lower().split())
    return f"geo:fwdgeo:en:v1:{normalized}"


async def get_cached(redis_url: str, key: str, timeout: float = 1.5) -> dict | None:
    try:
        import redis.asyncio as redis

        client = redis.from_url(redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            raw = await client.get(key)
            return json.loads(raw) if raw else None
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001
        logger.debug("cache get failed: %s", exc)
        return None


async def set_cached(redis_url: str, key: str, value: dict, ttl: int, timeout: float = 1.5) -> None:
    try:
        import redis.asyncio as redis

        client = redis.from_url(redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            await client.set(key, json.dumps(value, default=str), ex=ttl)
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001
        logger.debug("cache set failed: %s", exc)
