"""Best-effort Redis cache for hot retrievals (degrades gracefully if Redis is down)."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

logger = logging.getLogger("cs.rag.cache")


def make_key(org_id: int, query: str, complaint_type: str | None) -> str:
    normalized = " ".join(query.lower().split())
    digest = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"rag:retrieve:{org_id}:{complaint_type or '-'}:{digest}"


async def get_cached(redis_url: str, key: str, timeout: float = 1.5) -> dict | None:
    try:
        import redis.asyncio as redis

        client = redis.from_url(redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            raw = await client.get(key)
            return json.loads(raw) if raw else None
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001 - cache must never break retrieval
        logger.debug("cache get failed: %s", exc)
        return None


async def set_cached(redis_url: str, key: str, value: dict[str, Any], ttl: int, timeout: float = 1.5) -> None:
    try:
        import redis.asyncio as redis

        client = redis.from_url(redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            await client.set(key, json.dumps(value, default=str), ex=ttl)
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001
        logger.debug("cache set failed: %s", exc)
