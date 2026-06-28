"""Shared JWT helpers used by both the auth-service (issuer) and the gateway
(verifier), so the two can never drift on algorithm or claim handling.

Password hashing lives in the auth-service only (the gateway never hashes).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt


class TokenError(Exception):
    """Raised when a token is missing, malformed, expired or otherwise invalid."""


def create_token(
    *,
    subject: str | int,
    secret: str,
    expires_in: timedelta,
    token_type: str,
    algorithm: str = "HS256",
    extra: dict[str, Any] | None = None,
    jti: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Create a signed JWT and return (token, payload).

    The payload always contains: sub, type, iat, exp, jti.
    """
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_in).timestamp()),
        "jti": jti or uuid4().hex,
    }
    if extra:
        payload.update(extra)
    token = jwt.encode(payload, secret, algorithm=algorithm)
    return token, payload


def decode_token(token: str, secret: str, algorithms: tuple[str, ...] = ("HS256",)) -> dict[str, Any]:
    """Decode and verify a JWT. Raises TokenError on any problem."""
    try:
        return jwt.decode(token, secret, algorithms=list(algorithms))
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Token has expired") from exc
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid token") from exc
