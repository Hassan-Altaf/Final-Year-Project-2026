"""Complaint Service entry point.

Run locally:
  uvicorn complaint_service.main:app --app-dir services/complaint-service --port 8004
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs_common.app import create_app

from .api.complaints_router import router as complaints_router
from .api.internal_router import router as internal_router
from .config import get_settings
from .core.db import dispose_engine

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    yield
    await dispose_engine()


app = create_app(
    settings, title="Complaint Service", routers=[complaints_router, internal_router], lifespan=lifespan
)
