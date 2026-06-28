"""Dependency connectivity probes used by the readiness endpoint.

These are intentionally lightweight and fail-safe: a probe returns ``False``
rather than raising if the dependency is missing or unreachable, so a service
can still boot and report "degraded" while Postgres or Redis are being set up.
Full connection pools (SQLAlchemy engine, Redis pub/sub) arrive in later phases.
"""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger("cs.clients")


async def ping_postgres(dsn: str, timeout: float = 2.0) -> bool:
    """Return True if a PostgreSQL ``SELECT 1`` succeeds within ``timeout``."""
    try:
        import asyncpg  # imported lazily so the dep is optional at import time

        conn = await asyncio.wait_for(asyncpg.connect(dsn), timeout)
        try:
            await conn.execute("SELECT 1")
        finally:
            await conn.close()
        return True
    except Exception as exc:  # noqa: BLE001 - readiness must never raise
        logger.debug("postgres ping failed: %s", exc)
        return False


async def ping_redis(url: str, timeout: float = 2.0) -> bool:
    """Return True if Redis answers PING within ``timeout``."""
    try:
        import redis.asyncio as redis  # lazy import

        client = redis.from_url(url, socket_connect_timeout=timeout, socket_timeout=timeout)
        try:
            return bool(await client.ping())
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001 - readiness must never raise
        logger.debug("redis ping failed: %s", exc)
        return False
