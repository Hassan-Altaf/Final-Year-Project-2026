"""Gateway-side authentication: verify access tokens and derive trusted identity.

The gateway is the trust boundary. It verifies the JWT once, then forwards the
caller's identity to downstream services via X-User-* headers. Any client-supplied
X-User-* headers are stripped by the proxy so identity cannot be spoofed.
"""

from __future__ import annotations

from typing import Any

from cs_common.errors import UnauthorizedError
from cs_common.security import TokenError, decode_token

from .config import get_settings

settings = get_settings()

# Public gateway paths (exact, after the prefix). Everything else needs a token.
PUBLIC_PATHS: set[str] = {
    "/api/auth/login",
    "/api/auth/refresh",
    "/api/auth/logout",
    "/api/auth/mfa/verify",
    "/api/auth/password/forgot",
    "/api/auth/password/reset",
    # Stateless geocode utilities used by the citizen map (no sensitive data).
    "/api/geo/reverse-geocode",
    "/api/geo/forward-geocode",
}

# Public path prefixes (the citizen chatbot flow has no login).
PUBLIC_PREFIXES: tuple[str, ...] = ("/api/conversation",)

# Public (prefix, suffix) rules — for path-parameterized citizen endpoints, e.g.
# GET /api/complaints/{id}/track and /{id}/pdf (track timeline + download by ID).
PUBLIC_SUFFIX_RULES: tuple[tuple[str, str], ...] = (
    ("/api/complaints/", "/track"),
    ("/api/complaints/", "/pdf"),
    # Citizen resolution feedback, submitted from the public Track page (FR-27).
    ("/api/complaints/", "/feedback"),
)

# Identity headers the gateway sets and therefore must never accept from clients.
SPOOFABLE_HEADERS = {"x-user-id", "x-user-role", "x-user-org", "x-internal-key"}


def is_public_path(path: str) -> bool:
    if path in PUBLIC_PATHS:
        return True
    if any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES):
        return True
    return any(
        path.startswith(prefix) and path.endswith(suffix)
        for prefix, suffix in PUBLIC_SUFFIX_RULES
    )


def bearer_from_header(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


def authenticate(token: str | None) -> dict[str, Any]:
    """Verify an access token, returning its claims. Raises UnauthorizedError."""
    if not token:
        raise UnauthorizedError("Authentication required.")
    try:
        claims = decode_token(token, settings.jwt_secret, (settings.jwt_algorithm,))
    except TokenError as exc:
        raise UnauthorizedError(str(exc)) from exc
    if claims.get("type") != "access":
        raise UnauthorizedError("Invalid token type.")
    return claims
