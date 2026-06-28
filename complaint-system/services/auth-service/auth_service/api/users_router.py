from __future__ import annotations

from fastapi import APIRouter, Depends

from ..core.deps import CurrentUser, SessionDep, require_admin
from ..core.roles import UserRole
from ..schemas.user import UserCreate, UserOut, UserUpdate
from ..services import audit_service, user_service

# Every account-management route is admin-only (FR-29).
router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_admin)])


@router.post("", response_model=UserOut, status_code=201, summary="Create a user")
async def create_user(payload: UserCreate, session: SessionDep, admin: CurrentUser) -> UserOut:
    user = await user_service.create_user(session, payload)
    await audit_service.record(
        session, actor=admin, action="user.created", target_type="user",
        target_id=str(user.id), org_id=user.org_id, detail=f"{user.email} ({user.role})",
    )
    return UserOut.model_validate(user)


@router.get("", response_model=list[UserOut], summary="List / filter users")
async def list_users(
    session: SessionDep,
    org_id: int | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
) -> list[UserOut]:
    users = await user_service.list_users(
        session, org_id=org_id, role=role.value if role else None, is_active=is_active
    )
    return [UserOut.model_validate(u) for u in users]


@router.patch("/{user_id}", response_model=UserOut, summary="Update a user")
async def update_user(user_id: int, payload: UserUpdate, session: SessionDep, admin: CurrentUser) -> UserOut:
    user = await user_service.update_user(session, user_id, payload)
    await audit_service.record(
        session, actor=admin, action="user.updated", target_type="user",
        target_id=str(user.id), org_id=user.org_id, detail=user.email,
    )
    return UserOut.model_validate(user)


@router.post("/{user_id}/activate", response_model=UserOut, summary="Activate a user")
async def activate_user(user_id: int, session: SessionDep, admin: CurrentUser) -> UserOut:
    user = await user_service.set_active(session, user_id, True)
    await audit_service.record(
        session, actor=admin, action="user.activated", target_type="user",
        target_id=str(user.id), org_id=user.org_id, detail=user.email,
    )
    return UserOut.model_validate(user)


@router.post("/{user_id}/deactivate", response_model=UserOut, summary="Deactivate a user")
async def deactivate_user(user_id: int, session: SessionDep, admin: CurrentUser) -> UserOut:
    user = await user_service.set_active(session, user_id, False)
    await audit_service.record(
        session, actor=admin, action="user.deactivated", target_type="user",
        target_id=str(user.id), org_id=user.org_id, detail=user.email,
    )
    return UserOut.model_validate(user)
