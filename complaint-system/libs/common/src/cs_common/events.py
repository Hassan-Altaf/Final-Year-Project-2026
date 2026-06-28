"""Minimal Redis pub/sub event publishing, used for async cross-service events
(e.g. user.created, status changes). Fails soft: if Redis is unavailable the
event is logged and dropped rather than breaking the request.
"""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger("cs.events")


async def publish_event(redis_url: str, channel: str, payload: dict[str, Any], timeout: float = 2.0) -> bool:
    """Publish a JSON event to a Redis channel. Returns False (and logs) on failure."""
    try:
        import redis.asyncio as redis  # lazy import

        client = redis.from_url(redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            await client.publish(channel, json.dumps(payload, default=str))
            logger.info("event_published", extra={"channel": channel})
            return True
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001 - publishing must never break the caller
        logger.warning("event_publish_failed channel=%s error=%s", channel, exc)
        return False
