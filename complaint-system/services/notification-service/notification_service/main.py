"""Notification Service entry point.

Run locally:
  uvicorn notification_service.main:app --app-dir services/notification-service --port 8006

On startup it launches (in-process) the Redis event consumer and the SLA
auto-escalation scheduler, so `python scripts/dev.py start` runs them automatically.
Both are graceful: no Redis / no provider keys still works (mock mode + direct calls).
"""

from __future__ import annotations

import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs_common.app import create_app

from .api.notifications_router import router as notifications_router
from .config import get_settings
from .core.db import dispose_engine
from .services.consumer import run_consumer
from .services.scheduler import run_scheduler

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    tasks: list[asyncio.Task] = []
    if settings.notify_consumer_enabled:
        tasks.append(asyncio.create_task(run_consumer()))
    if settings.notify_scheduler_enabled:
        tasks.append(asyncio.create_task(run_scheduler()))
    yield
    for task in tasks:
        task.cancel()
    for task in tasks:
        with contextlib.suppress(asyncio.CancelledError):
            await task
    await dispose_engine()


app = create_app(
    settings, title="Notification Service", routers=[notifications_router], lifespan=lifespan
)
