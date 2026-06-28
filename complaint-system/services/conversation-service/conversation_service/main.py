"""Conversation Service entry point.

Run locally:
  uvicorn conversation_service.main:app --app-dir services/conversation-service --port 8003
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs_common.app import create_app

from .api.chat_router import router as chat_router
from .config import get_settings
from .core.db import dispose_engine

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.photo_dir.mkdir(parents=True, exist_ok=True)
    yield
    await dispose_engine()


app = create_app(settings, title="Conversation Service", routers=[chat_router], lifespan=lifespan)
