"""Password hashing and token creation/verification for the auth-service.

Token primitives come from cs_common (shared with the gateway); this module adds
the auth-service's claim structure and bcrypt password hashing.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt

from cs_common.security import create_token, decode_token

from ..config import get_settings

settings = get_settings()

ACCESS = "access"
REFRESH = "refresh"

# bcrypt operates on the first 72 bytes of the input; truncate explicitly
# (this is standard bcrypt behaviour and avoids ValueError on long inputs).
_BCRYPT_MAX_BYTES = 72


def _to_bytes(plain: str) -> bytes:
    return plain.encode("utf-8")[:_BCRYPT_MAX_BYTES]


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(_to_bytes(plain), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_to_bytes(plain), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(*, user_id: int, role: str, org_id: int | None) -> str:
    token, _ = create_token(
        subject=user_id,
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_in=timedelta(hours=settings.jwt_expiry_hours),
        token_type=ACCESS,
        extra={"role": role, "org_id": org_id},
    )
    return token


def create_refresh_token(*, user_id: int) -> tuple[str, str, datetime]:
    """Return (token, jti, expires_at) for server-side tracking."""
    expires_in = timedelta(days=settings.jwt_refresh_expiry_days)
    token, payload = create_token(
        subject=user_id,
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_in=expires_in,
        token_type=REFRESH,
    )
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    return token, payload["jti"], expires_at


def decode(token: str) -> dict[str, Any]:
    return decode_token(token, settings.jwt_secret, (settings.jwt_algorithm,))


def access_expires_in_seconds() -> int:
    return settings.jwt_expiry_hours * 3600
