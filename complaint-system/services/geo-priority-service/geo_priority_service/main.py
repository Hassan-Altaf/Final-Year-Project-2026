"""Geo & Priority Service entry point.

Run locally:
  uvicorn geo_priority_service.main:app --app-dir services/geo-priority-service --port 8005
"""

from __future__ import annotations

import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs_common.app import create_app

from .api.geo_router import router as geo_router
from .config import get_settings
from .core.db import dispose_engine
from .services.event_consumer import run_consumer

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    consumer_task: asyncio.Task | None = None
    if settings.geo_event_consumer_enabled:
        consumer_task = asyncio.create_task(run_consumer())
    yield
    if consumer_task is not None:
        consumer_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await consumer_task
    await dispose_engine()


app = create_app(settings, title="Geo & Priority Service", routers=[geo_router], lifespan=lifespan)
