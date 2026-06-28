"""SLA auto-escalation scheduler (FR-26).

A lightweight async interval loop (no extra dependency; an APScheduler job would be
the drop-in alternative). Every poll it asks complaint-service for complaints past
their resolution SLA and escalates each. complaint-service performs the state change
and emits `complaint.escalated`, which the dispatcher turns into notifications — so
escalation works with or without a broker. Idempotent: the overdue query excludes
already-escalated complaints, so none is escalated twice.
"""

from __future__ import annotations

import asyncio
import logging

from ..config import get_settings
from . import clients

logger = logging.getLogger("cs.notification.scheduler")
settings = get_settings()


async def run_once() -> int:
    """Escalate every overdue complaint. Returns how many were escalated."""
    overdue = await clients.list_overdue()
    escalated = 0
    for complaint in overdue:
        result = await clients.escalate(complaint["complaint_id"])
        if result and result.get("escalated"):
            escalated += 1
    if escalated:
        logger.info("sla_escalation escalated=%s of overdue=%s", escalated, len(overdue))
    return escalated


async def run_scheduler() -> None:
    """Poll on an interval until cancelled."""
    interval = max(settings.notify_poll_interval_seconds, 5)
    logger.info("SLA escalation scheduler started (every %ss)", interval)
    while True:
        try:
            await run_once()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - a scan failure must not kill the loop
            logger.warning("sla_scan_failed error=%s", exc)
        await asyncio.sleep(interval)
