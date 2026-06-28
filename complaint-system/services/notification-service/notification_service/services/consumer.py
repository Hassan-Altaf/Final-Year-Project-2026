"""Redis subscriber for complaint + geo events (graceful if Redis is absent).

This is the broker path. The direct /internal/notify call is the broker-optional
path; both feed the same dispatcher and dedupe by event_id.
"""

from __future__ import annotations

import asyncio
import json
import logging

from ..config import get_settings
from ..core.db import SessionLocal
from . import dispatcher

logger = logging.getLogger("cs.notification.consumer")
settings = get_settings()

CHANNELS = ("events:complaint", "events:geo")


async def _handle(raw: str) -> None:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return
    try:
        async with SessionLocal() as session:
            await dispatcher.handle_event(session, payload)
    except Exception as exc:  # noqa: BLE001 - a bad event must not kill the consumer
        logger.warning("event_handle_failed error=%s", exc)


async def run_consumer() -> None:
    """Long-running subscriber; reconnects with backoff. Cancelled on shutdown."""
    try:
        import redis.asyncio as redis
    except Exception as exc:  # noqa: BLE001
        logger.info("redis client unavailable; notification consumer disabled (%s)", exc)
        return

    while True:
        try:
            client = redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=None)
            pubsub = client.pubsub()
            await pubsub.subscribe(*CHANNELS)
            logger.info("notification consumer subscribed to %s", ", ".join(CHANNELS))
            async for message in pubsub.listen():
                if message.get("type") == "message":
                    await _handle(message["data"])
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - reconnect on any Redis error
            logger.info("notification consumer reconnecting after error: %s", exc)
            await asyncio.sleep(3)
