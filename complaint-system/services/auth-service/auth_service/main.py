"""Auth Service entry point.

Run locally:  uvicorn auth_service.main:app --app-dir services/auth-service --port 8001
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from cs_common.app import create_app

from .api.admin_router import router as admin_router
from .api.auth_router import router as auth_router
from .api.internal_router import router as internal_router
from .api.organizations_router import router as organizations_router
from .api.users_router import router as users_router
from .config import get_settings
from .core.db import dispose_engine

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await dispose_engine()


app = create_app(
    settings,
    title="Auth Service",
    routers=[auth_router, users_router, organizations_router, internal_router, admin_router],
    lifespan=lifespan,
)
