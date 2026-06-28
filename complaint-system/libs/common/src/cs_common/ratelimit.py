"""In-memory rate limiting (per client IP). Suitable for local/single-instance
dev; for multi-instance deployments swap the store for Redis.

Provides:
- RateLimiter: a reusable sliding-window counter keyed by an arbitrary string.
- RateLimitMiddleware: applies a default limit per IP, with optional stricter
  limits for specific path prefixes (e.g. the login endpoint).
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .logging import request_id_var
from .responses import error_payload


class RateLimiter:
    """Sliding-window limiter: at most `max_requests` per `window_seconds` per key."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        now = now if now is not None else time.monotonic()
        bucket = self._hits[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            return False
        bucket.append(now)
        return True


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Central rate limiting. `path_overrides` is a list of (prefix, limiter)."""

    def __init__(
        self,
        app,
        *,
        max_requests: int,
        window_seconds: float,
        path_overrides: list[tuple[str, RateLimiter]] | None = None,
    ) -> None:
        super().__init__(app)
        self.default = RateLimiter(max_requests, window_seconds)
        self.path_overrides = path_overrides or []

    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        ip = _client_ip(request)
        path = request.url.path

        limiter = self.default
        bucket_name = "global"
        for prefix, override in self.path_overrides:
            if path.startswith(prefix):
                limiter = override
                bucket_name = prefix
                break

        if not limiter.allow(f"{ip}:{bucket_name}"):
            return JSONResponse(
                status_code=429,
                content=error_payload(
                    "rate_limited",
                    "Too many requests. Please slow down and try again shortly.",
                    request_id=request_id_var.get(),
                ),
            )
        return await call_next(request)
