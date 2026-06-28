"""API Gateway application entry point.

Run locally:  uvicorn gateway.main:app --app-dir services/gateway --port 8000
"""

from __future__ import annotations

from cs_common.app import create_app
from cs_common.ratelimit import RateLimiter, RateLimitMiddleware

from .config import get_settings
from .proxy import build_proxy_router, gateway_readiness_checks, lifespan

settings = get_settings()

app = create_app(
    settings,
    title="API Gateway",
    routers=[build_proxy_router()],
    readiness_checks=gateway_readiness_checks(),
    include_default_checks=False,  # the gateway has no direct DB/Redis dependency
    lifespan=lifespan,
)

# Central rate limiting (per client IP), with a stricter limit for the login path.
app.add_middleware(
    RateLimitMiddleware,
    max_requests=settings.rate_limit_max,
    window_seconds=settings.rate_limit_window_seconds,
    path_overrides=[
        (
            "/api/auth/login",
            RateLimiter(settings.login_rate_limit_max, settings.login_rate_limit_window_seconds),
        ),
    ],
)
