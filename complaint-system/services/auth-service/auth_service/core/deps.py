"""Reusable FastAPI dependencies for authentication and RBAC."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.errors import ForbiddenError, UnauthorizedError
from cs_common.security import TokenError

from ..config import get_settings
from ..models.user import User
from ..repositories.user_repo import UserRepository
from .roles import UserRole
from .security import ACCESS, decode
from .db import get_session

_bearer = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """Resolve the live, active user from a valid access token."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Authentication required.")

    try:
        payload = decode(credentials.credentials)
    except TokenError as exc:
        raise UnauthorizedError(str(exc)) from exc

    if payload.get("type") != ACCESS:
        raise UnauthorizedError("Invalid token type.")

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Invalid token subject.") from exc

    user = await UserRepository(session).get_by_id(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Account not found or deactivated.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    """Dependency factory enforcing that the current user has one of `roles`."""
    allowed = {r.value for r in roles}

    async def _dependency(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise ForbiddenError("You do not have permission to perform this action.")
        return user

    return _dependency


require_admin = require_roles(UserRole.ADMIN)


async def allow_internal_or_user(
    request: Request,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User | None:
    """Allow a trusted internal service (X-Internal-Key) or an authenticated user.

    Used by read-only endpoints other services need (e.g. the organization list
    the conversation-service shows to citizens).
    """
    key = get_settings().internal_api_key
    if key and request.headers.get("x-internal-key") == key:
        return None  # trusted internal/system caller
    return await get_current_user(session, credentials)


def ensure_same_org(user: User, target_org_id: int | None) -> None:
    """Officers/field teams may only act within their own org. Admins bypass."""
    if user.role == UserRole.ADMIN.value:
        return
    if target_org_id is None or user.org_id != target_org_id:
        raise ForbiddenError("You can only access data for your own organization.")
