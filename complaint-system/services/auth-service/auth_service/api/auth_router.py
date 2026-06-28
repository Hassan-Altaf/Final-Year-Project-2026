from __future__ import annotations

from fastapi import APIRouter, Request
from typing import Union

from cs_common.errors import AppError
from cs_common.ratelimit import RateLimiter

from ..config import get_settings
from ..core.deps import CurrentUser, SessionDep
from ..schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    MessageResponse,
    MfaChallengeResponse,
    MfaEnableRequest,
    MfaSetupResponse,
    MfaVerifyRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenPair,
)
from ..schemas.user import UserOut
from ..services import auth_service

settings = get_settings()
router = APIRouter(tags=["auth"])

_login_limiter = RateLimiter(settings.login_rate_limit_max, settings.login_rate_limit_window_seconds)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/login", summary="Authenticate and issue tokens (or MFA challenge)")
async def login(payload: LoginRequest, request: Request, session: SessionDep) -> Union[LoginResponse, MfaChallengeResponse]:
    if not _login_limiter.allow(f"login:{_client_ip(request)}"):
        raise AppError("Too many login attempts. Please wait a moment and try again.", code="rate_limited", status_code=429)
    return await auth_service.login(session, email=payload.email, password=payload.password)


@router.post("/mfa/verify", response_model=LoginResponse, summary="Complete MFA sign-in")
async def mfa_verify(payload: MfaVerifyRequest, session: SessionDep) -> LoginResponse:
    return await auth_service.verify_mfa(session, mfa_token=payload.mfa_token, code=payload.code)


@router.get("/mfa/setup", response_model=MfaSetupResponse, summary="Generate MFA secret (authenticated)")
async def mfa_setup(user: CurrentUser) -> MfaSetupResponse:
    return auth_service.setup_mfa(user)


@router.post("/mfa/enable", response_model=MessageResponse, summary="Enable MFA after verifying code")
async def mfa_enable(payload: MfaEnableRequest, session: SessionDep, user: CurrentUser) -> MessageResponse:
    await auth_service.enable_mfa(session, user, secret=payload.secret, code=payload.code)
    return MessageResponse(message="Two-factor authentication enabled.")


@router.post("/mfa/disable", response_model=MessageResponse, summary="Disable MFA")
async def mfa_disable(session: SessionDep, user: CurrentUser) -> MessageResponse:
    await auth_service.disable_mfa(session, user)
    return MessageResponse(message="Two-factor authentication disabled.")


@router.post("/password/forgot", response_model=MessageResponse, summary="Request password reset email")
async def forgot_password(payload: ForgotPasswordRequest, session: SessionDep) -> MessageResponse:
    msg = await auth_service.forgot_password(session, email=payload.email)
    return MessageResponse(message=msg)


@router.post("/password/reset", response_model=MessageResponse, summary="Reset password with token")
async def reset_password(payload: ResetPasswordRequest, session: SessionDep) -> MessageResponse:
    await auth_service.reset_password(session, token=payload.token, new_password=payload.new_password)
    return MessageResponse(message="Password updated. You can sign in now.")


@router.post("/refresh", response_model=TokenPair, summary="Rotate tokens from a refresh token")
async def refresh(payload: RefreshRequest, session: SessionDep) -> TokenPair:
    return await auth_service.refresh(session, refresh_token=payload.refresh_token)


@router.post("/logout", summary="Revoke a refresh token")
async def logout(payload: LogoutRequest, session: SessionDep) -> dict[str, bool]:
    await auth_service.logout(session, refresh_token=payload.refresh_token)
    return {"success": True}


@router.get("/me", response_model=UserOut, summary="Current authenticated user")
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
