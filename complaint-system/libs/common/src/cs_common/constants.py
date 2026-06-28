"""Service topology registry.

This is the single source of truth for which microservices exist, their local
ports, their importable package names, and the public route prefix the API
gateway exposes for each. The gateway, the run scripts and the readiness probes
all read from here so the topology is never duplicated.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceInfo:
    """Static description of one microservice in the system."""

    name: str  # canonical, kebab-case name and folder, e.g. "auth-service"
    package: str  # importable Python package, e.g. "auth_service"
    port: int  # local Uvicorn port
    prefix: str  # public gateway route prefix, e.g. "/api/auth" ("" for the gateway)


# Ordered so the gateway is first; later phases add routes, never re-port.
SERVICES: dict[str, ServiceInfo] = {
    "gateway": ServiceInfo("gateway", "gateway", 8000, ""),
    "auth-service": ServiceInfo("auth-service", "auth_service", 8001, "/api/auth"),
    "rag-service": ServiceInfo("rag-service", "rag_service", 8002, "/api/rag"),
    "conversation-service": ServiceInfo(
        "conversation-service", "conversation_service", 8003, "/api/conversation"
    ),
    "complaint-service": ServiceInfo(
        "complaint-service", "complaint_service", 8004, "/api/complaints"
    ),
    "geo-priority-service": ServiceInfo(
        "geo-priority-service", "geo_priority_service", 8005, "/api/geo"
    ),
    "notification-service": ServiceInfo(
        "notification-service", "notification_service", 8006, "/api/notifications"
    ),
}


def downstream_services() -> list[ServiceInfo]:
    """Every service the gateway proxies to (i.e. all except the gateway)."""
    return [s for s in SERVICES.values() if s.name != "gateway"]


def service_base_url(info: ServiceInfo, host: str = "127.0.0.1") -> str:
    """Local base URL for a service, used for proxying and readiness pings."""
    return f"http://{host}:{info.port}"
