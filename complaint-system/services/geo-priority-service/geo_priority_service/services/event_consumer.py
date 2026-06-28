"""Optional Redis subscriber: run cluster detection on `complaint.created`.

This is the event-driven path. It is fully graceful — if Redis is unavailable the
task simply idles/retries and the direct POST /detect-cluster call (made by
complaint-service after creation) still does the job. Both paths are idempotent.
"""

from __future__ import annotations

import asyncio
import json
import logging

from .. config import get_settings
from ..core.db import SessionLocal
from . import cluster

logger = logging.getLogger("cs.geo.consumer")
settings = get_settings()

COMPLAINT_CHANNEL = "events:complaint"


async def _handle(message: dict) -> None:
    if message.get("event") != "complaint.created":
        return
    complaint_id = message.get("complaint_id")
    if not complaint_id:
        return
    try:
        async with SessionLocal() as session:
            await cluster.detect_for_complaint(session, complaint_id)
    except Exception as exc:  # noqa: BLE001 - a bad event must not kill the consumer
        logger.warning("cluster_consume_failed id=%s error=%s", complaint_id, exc)


async def run_consumer() -> None:
    """Long-running subscriber loop; reconnects with backoff. Cancelled on shutdown."""
    try:
        import redis.asyncio as redis
    except Exception as exc:  # noqa: BLE001
        logger.info("redis client unavailable; cluster event consumer disabled (%s)", exc)
        return

    while True:
        try:
            client = redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=None)
            pubsub = client.pubsub()
            await pubsub.subscribe(COMPLAINT_CHANNEL)
            logger.info("cluster event consumer subscribed to %s", COMPLAINT_CHANNEL)
            async for raw in pubsub.listen():
                if raw.get("type") != "message":
                    continue
                try:
                    await _handle(json.loads(raw["data"]))
                except json.JSONDecodeError:
                    continue
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - reconnect on any Redis error
            logger.info("cluster event consumer reconnecting after error: %s", exc)
            await asyncio.sleep(3)
