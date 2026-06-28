"""Authentication use-cases: login, MFA, password reset, refresh and logout."""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone

import httpx
import pyotp
from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.errors import UnauthorizedError, ValidationAppError
from cs_common.security import TokenError

from ..config import get_settings
from ..core.security import (
    REFRESH,
    access_expires_in_seconds,
    create_access_token,
    create_refresh_token,
    decode,
    hash_password,
    verify_password,
)
from ..models.user import User
from ..repositories.password_reset_repo import PasswordResetRepository
from ..repositories.refresh_token_repo import RefreshTokenRepository
from ..repositories.user_repo import UserRepository
from ..schemas.auth import LoginResponse, MfaChallengeResponse, MfaSetupResponse, TokenPair
from ..schemas.user import UserOut

logger = logging.getLogger("cs.auth")
settings = get_settings()

_BAD_CREDENTIALS = "Invalid email or password."
_MFA_PENDING: dict[str, tuple[int, datetime]] = {}


async def _issue_pair(session: AsyncSession, user: User) -> TokenPair:
    access = create_access_token(user_id=user.id, role=user.role, org_id=user.org_id)
    refresh, jti, expires_at = create_refresh_token(user_id=user.id)
    await RefreshTokenRepository(session).create(jti=jti, user_id=user.id, expires_at=expires_at)
    return TokenPair(access_token=access, refresh_token=refresh, expires_in=access_expires_in_seconds())


def _mfa_store(user_id: int) -> str:
    token = secrets.token_urlsafe(24)
    _MFA_PENDING[token] = (user_id, datetime.now(timezone.utc) + timedelta(minutes=5))
    return token


def _mfa_pop(token: str) -> int | None:
    entry = _MFA_PENDING.pop(token, None)
    if entry is None:
        return None
    user_id, expires = entry
    if expires < datetime.now(timezone.utc):
        return None
    return user_id


async def login(session: AsyncSession, *, email: str, password: str) -> LoginResponse | MfaChallengeResponse:
    user = await UserRepository(session).get_by_email(email)
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise UnauthorizedError(_BAD_CREDENTIALS)

    if user.mfa_enabled and user.mfa_secret:
        return MfaChallengeResponse(mfa_token=_mfa_store(user.id))

    pair = await _issue_pair(session, user)
    await session.commit()
    return LoginResponse(**pair.model_dump(), user=UserOut.model_validate(user))


async def verify_mfa(session: AsyncSession, *, mfa_token: str, code: str) -> LoginResponse:
    user_id = _mfa_pop(mfa_token)
    if user_id is None:
        raise UnauthorizedError("MFA session expired. Please sign in again.")
    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active or not user.mfa_secret:
        raise UnauthorizedError("Invalid MFA session.")
    if not pyotp.TOTP(user.mfa_secret).verify(code, valid_window=1):
        raise UnauthorizedError("Invalid authentication code.")
    pair = await _issue_pair(session, user)
    await session.commit()
    return LoginResponse(**pair.model_dump(), user=UserOut.model_validate(user))


def setup_mfa(user: User) -> MfaSetupResponse:
    secret = pyotp.random_base32()
    return MfaSetupResponse(
        secret=secret,
        otpauth_url=pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name="Citizen Portal"),
    )


async def enable_mfa(session: AsyncSession, user: User, *, secret: str, code: str) -> None:
    if not pyotp.TOTP(secret).verify(code, valid_window=1):
        raise ValidationAppError("Invalid code. Scan the QR and try again.")
    user.mfa_secret = secret
    user.mfa_enabled = True
    await session.commit()


async def disable_mfa(session: AsyncSession, user: User) -> None:
    user.mfa_secret = None
    user.mfa_enabled = False
    await session.commit()


async def forgot_password(session: AsyncSession, *, email: str) -> str:
    user = await UserRepository(session).get_by_email(email)
    if user is None or not user.is_active:
        return "If that email is registered, a reset link has been sent."
    raw = await PasswordResetRepository(session).create(user.id)
    await session.commit()
    reset_link = f"http://localhost:5173/reset-password?token={raw}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                "http://127.0.0.1:8006/internal/notify",
                json={
                    "event": "auth.password_reset",
                    "event_id": secrets.token_hex(16),
                    "org_id": user.org_id or 0,
                    "email": user.email,
                    "reset_link": reset_link,
                    "language": "en",
                },
                headers={"X-Internal-Key": settings.internal_api_key},
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("password_reset_email_failed: %s link=%s", exc, reset_link)
    return "If that email is registered, a reset link has been sent."


async def reset_password(session: AsyncSession, *, token: str, new_password: str) -> None:
    user_id = await PasswordResetRepository(session).consume(token)
    if user_id is None:
        raise ValidationAppError("Invalid or expired reset link.")
    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise ValidationAppError("Account not found.")
    user.password_hash = hash_password(new_password)
    await session.commit()


async def refresh(session: AsyncSession, *, refresh_token: str) -> TokenPair:
    try:
        payload = decode(refresh_token)
    except TokenError as exc:
        raise UnauthorizedError("Invalid or expired refresh token.") from exc
    if payload.get("type") != REFRESH:
        raise UnauthorizedError("Invalid token type.")
    jti = payload.get("jti")
    token_repo = RefreshTokenRepository(session)
    record = await token_repo.get_by_jti(jti) if jti else None
    if record is None or record.revoked or record.expires_at < datetime.now(timezone.utc):
        raise UnauthorizedError("Invalid or expired refresh token.")
    user = await UserRepository(session).get_by_id(record.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account not found or deactivated.")
    await token_repo.revoke(record.jti)
    pair = await _issue_pair(session, user)
    await session.commit()
    return pair


async def logout(session: AsyncSession, *, refresh_token: str) -> None:
    try:
        payload = decode(refresh_token)
    except TokenError:
        return
    jti = payload.get("jti")
    if jti:
        await RefreshTokenRepository(session).revoke(jti)
        await session.commit()
