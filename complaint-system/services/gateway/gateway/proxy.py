"""Reverse-proxy routing for the API gateway, with JWT enforcement.

For every downstream service the gateway registers a catch-all route under that
service's public prefix and forwards the request, stripping the prefix:

    client  -->  GET http://localhost:8000/api/auth/me   (Bearer token)
    gateway -->  GET http://127.0.0.1:8001/me            (+ X-User-* identity)

Public paths (login/refresh/logout) skip verification; everything else requires a
valid access token. Client-supplied X-User-* headers are always stripped.
"""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import StreamingResponse

from cs_common.constants import ServiceInfo, downstream_services, service_base_url
from cs_common.health import Check
from cs_common.logging import request_id_var
from cs_common.responses import error_payload

from .security import (
    SPOOFABLE_HEADERS,
    authenticate,
    bearer_from_header,
    is_public_path,
)

logger = logging.getLogger("cs.gateway")

_HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "host", "content-length",
}

_PROXY_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(30.0, connect=5.0), follow_redirects=False
    )
    logger.info("gateway_started")
    try:
        yield
    finally:
        await app.state.http_client.aclose()
        logger.info("gateway_stopped")


def build_proxy_router() -> APIRouter:
    router = APIRouter()
    for info in downstream_services():
        _register_proxy(router, info)
    return router


def _register_proxy(router: APIRouter, info: ServiceInfo) -> None:
    prefix = info.prefix
    base = service_base_url(info)

    @router.api_route(
        f"{prefix}/{{path:path}}",
        methods=_PROXY_METHODS,
        name=f"proxy_{info.package}",
        include_in_schema=False,
    )
    async def proxy(request: Request, path: str = "") -> Response:
        client: httpx.AsyncClient = request.app.state.http_client
        full_path = f"{prefix}/{path}" if path else prefix
        target_url = f"{base}/{path}"

        # Forward headers, dropping hop-by-hop and any spoofed identity headers.
        headers = {
            key: value
            for key, value in request.headers.items()
            if key.lower() not in _HOP_BY_HOP and key.lower() not in SPOOFABLE_HEADERS
        }
        headers["x-request-id"] = request_id_var.get()

        # Enforce auth for non-public paths and inject trusted identity.
        if request.method != "OPTIONS" and not is_public_path(full_path):
            claims = authenticate(bearer_from_header(request.headers.get("authorization")))
            headers["X-User-Id"] = str(claims.get("sub", ""))
            headers["X-User-Role"] = str(claims.get("role", ""))
            if claims.get("org_id") is not None:
                headers["X-User-Org"] = str(claims["org_id"])

        body = await request.body()
        is_stream = path.endswith("stream") or request.headers.get("accept") == "text/event-stream"
        try:
            if is_stream:
                req = client.build_request(
                    request.method, target_url, params=request.query_params, headers=headers, content=body,
                )
                upstream = await client.send(req, stream=True)
                response_headers = {
                    key: value for key, value in upstream.headers.items() if key.lower() not in _HOP_BY_HOP
                }

                async def body_iter():
                    async for chunk in upstream.aiter_bytes():
                        yield chunk

                return StreamingResponse(
                    body_iter(),
                    status_code=upstream.status_code,
                    headers=response_headers,
                    media_type=upstream.headers.get("content-type"),
                )

            upstream = await client.request(
                request.method, target_url, params=request.query_params, headers=headers, content=body,
            )
        except httpx.ConnectError:
            logger.warning("upstream_unreachable", extra={"service": info.name})
            return Response(
                status_code=503,
                content=json.dumps(
                    error_payload(
                        "service_unavailable",
                        f"The {info.name} is not reachable.",
                        request_id=request_id_var.get(),
                    )
                ).encode("utf-8"),
                media_type="application/json",
            )

        response_headers = {
            key: value
            for key, value in upstream.headers.items()
            if key.lower() not in _HOP_BY_HOP
        }
        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            headers=response_headers,
            media_type=upstream.headers.get("content-type"),
        )


def gateway_readiness_checks() -> list[Check]:
    return [(info.name, _make_ping(info)) for info in downstream_services()]


def _make_ping(info: ServiceInfo):
    async def _ping() -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{service_base_url(info)}/health")
                return resp.status_code == 200
        except Exception:  # noqa: BLE001
            return False

    return _ping
