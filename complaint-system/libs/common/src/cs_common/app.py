"""FastAPI application factory shared by every microservice.

``create_app`` wires the cross-cutting concerns once — structured logging, CORS,
request-id/access middleware, the standard exception handlers, and the
health/readiness routes — so each service's ``main.py`` stays a few lines.
"""

from __future__ import annotations

from typing import Awaitable, Callable

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .clients import ping_postgres, ping_redis
from .errors import register_exception_handlers
from .health import Check, build_health_router
from .logging import setup_logging
from .middleware import RequestContextMiddleware
from .version import __version__


def create_app(
    settings,
    *,
    title: str | None = None,
    routers: list | None = None,
    readiness_checks: list[Check] | None = None,
    include_default_checks: bool = True,
    lifespan: Callable[..., Awaitable] | None = None,
) -> FastAPI:
    """Build a configured FastAPI app for a service.

    Args:
        settings: a ``BaseServiceSettings`` (or subclass) instance.
        title: human-facing API title (defaults to the service name).
        routers: extra ``APIRouter`` objects to include.
        readiness_checks: extra dependency checks for ``/health/ready``.
        include_default_checks: also probe Postgres and Redis (default True).
        lifespan: optional async lifespan context manager.
    """
    setup_logging(settings.service_name, settings.log_level, settings.log_json)

    app = FastAPI(title=title or settings.service_name, version=__version__, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    checks: list[Check] = list(readiness_checks or [])
    if include_default_checks:
        checks.append(("postgres", lambda: ping_postgres(settings.postgres_dsn)))
        checks.append(("redis", lambda: ping_redis(settings.redis_url)))
    app.include_router(build_health_router(settings, checks))

    @app.get("/", tags=["meta"], include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "service": settings.service_name,
            "version": __version__,
            "environment": settings.environment,
            "docs": "/docs",
        }

    for router in routers or []:
        app.include_router(router)

    app.state.settings = settings
    return app
