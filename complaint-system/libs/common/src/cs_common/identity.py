"""Caller identity derived from gateway-forwarded headers.

The API gateway verifies the JWT and forwards a trusted identity to downstream
services via X-User-Id / X-User-Role / X-User-Org (stripping any client-supplied
values first). Downstream services use these dependencies to authorize requests
without re-verifying the token.

NOTE: this trust model assumes downstream services are only reachable through the
gateway. In production they must not be publicly exposed.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from .errors import ForbiddenError, UnauthorizedError


# Role used for trusted internal service-to-service callers.
SYSTEM_ROLE = "SYSTEM"


@dataclass(frozen=True)
class Identity:
    user_id: int | None
    role: str | None
    org_id: int | None


def identity_from_headers(request: Request) -> Identity:
    raw_id = request.headers.get("x-user-id")
    raw_org = request.headers.get("x-user-org")
    return Identity(
        user_id=int(raw_id) if raw_id and raw_id.isdigit() else None,
        role=request.headers.get("x-user-role") or None,
        org_id=int(raw_org) if raw_org and raw_org.isdigit() else None,
    )


def get_identity(request: Request) -> Identity:
    """Dependency: require an authenticated identity (set by the gateway)."""
    identity = identity_from_headers(request)
    if identity.user_id is None or not identity.role:
        raise UnauthorizedError("Authentication required.")
    return identity


def require_roles(*roles: str):
    """Dependency factory enforcing that the caller has one of `roles`."""
    allowed = set(roles)

    def _dependency(request: Request) -> Identity:
        identity = get_identity(request)
        if identity.role not in allowed:
            raise ForbiddenError("You do not have permission to perform this action.")
        return identity

    return _dependency


def ensure_org_access(identity: Identity, org_id: int) -> None:
    """Admins and internal services act on any org; others only on their own (FR-21)."""
    if identity.role in ("ADMIN", SYSTEM_ROLE):
        return
    if identity.org_id != org_id:
        raise ForbiddenError("You can only access data for your own organization.")


def allow_internal_or_identity(internal_key: str):
    """Dependency factory: accept a trusted internal call (X-Internal-Key) as a
    SYSTEM identity, otherwise fall back to a user identity from gateway headers.
    """

    def _dependency(request: Request) -> Identity:
        provided = request.headers.get("x-internal-key")
        if internal_key and provided and provided == internal_key:
            return Identity(user_id=None, role=SYSTEM_ROLE, org_id=None)
        return get_identity(request)

    return _dependency


def require_internal(internal_key: str):
    """Dependency factory for internal-only endpoints: require a valid X-Internal-Key
    (trusted service-to-service call). Rejects everything else.
    """

    def _dependency(request: Request) -> Identity:
        provided = request.headers.get("x-internal-key")
        if internal_key and provided and provided == internal_key:
            return Identity(user_id=None, role=SYSTEM_ROLE, org_id=None)
        raise UnauthorizedError("Internal service authentication required.")

    return _dependency
