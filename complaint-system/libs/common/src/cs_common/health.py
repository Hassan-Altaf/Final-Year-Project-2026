"""Liveness and readiness probes.

``/health``        — liveness: the process is up and serving (always 200).
``/health/ready``  — readiness: runs the supplied dependency checks concurrently
                     and returns 200 ("ready") only if all pass, else 503
                     ("degraded") with a per-check breakdown.
"""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from .version import __version__

# A readiness check is a (name, async-callable-returning-bool) pair.
Check = tuple[str, Callable[[], Awaitable[bool]]]


def build_health_router(settings, checks: list[Check]) -> APIRouter:
    router = APIRouter(tags=["health"])

    @router.get("/health", summary="Liveness probe")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": settings.service_name,
            "environment": settings.environment,
            "version": __version__,
        }

    @router.get("/health/ready", summary="Readiness probe")
    async def ready() -> JSONResponse:
        results: dict[str, bool] = {}
        if checks:
            outcomes = await asyncio.gather(
                *(check() for _, check in checks), return_exceptions=True
            )
            for (name, _), outcome in zip(checks, outcomes):
                results[name] = outcome is True
        all_ok = all(results.values()) if results else True
        return JSONResponse(
            status_code=200 if all_ok else 503,
            content={
                "status": "ready" if all_ok else "degraded",
                "service": settings.service_name,
                "version": __version__,
                "checks": results,
            },
        )

    return router
