"""Account management use-cases (admin-only at the API layer)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.errors import ConflictError, NotFoundError, ValidationAppError

from ..core.roles import UserRole
from ..core.security import hash_password
from ..events.publisher import publish_user_created
from ..models.user import User
from ..repositories.organization_repo import OrganizationRepository
from ..repositories.user_repo import UserRepository
from ..schemas.user import UserCreate, UserUpdate


async def _validate_org_for_role(session: AsyncSession, role: UserRole, org_id: int | None) -> None:
    if role == UserRole.ADMIN:
        if org_id is not None:
            raise ValidationAppError("Admin users must not be bound to an organization.")
        return
    # Officers and field teams must belong to an existing organization.
    if org_id is None:
        raise ValidationAppError(f"{role.value} requires an organization (org_id).")
    if await OrganizationRepository(session).get_by_id(org_id) is None:
        raise NotFoundError(f"Organization {org_id} does not exist.")


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    repo = UserRepository(session)
    if await repo.get_by_email(data.email) is not None:
        raise ConflictError("A user with this email already exists.")

    await _validate_org_for_role(session, data.role, data.org_id)

    user = User(
        name=data.name,
        email=data.email.lower(),
        phone=data.phone,
        password_hash=hash_password(data.password),
        role=data.role.value,
        org_id=data.org_id,
        is_active=True,
    )
    await repo.add(user)
    await session.commit()

    created = await repo.get_by_id(user.id)
    assert created is not None
    await publish_user_created(created)
    return created


async def list_users(
    session: AsyncSession,
    *,
    org_id: int | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> list[User]:
    return await UserRepository(session).list(org_id=org_id, role=role, is_active=is_active)


async def update_user(session: AsyncSession, user_id: int, data: UserUpdate) -> User:
    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if user is None:
        raise NotFoundError("User not found.")

    new_role = data.role or UserRole(user.role)
    new_org = data.org_id if data.org_id is not None else user.org_id
    if data.role is not None or data.org_id is not None:
        await _validate_org_for_role(session, new_role, new_org)

    if data.name is not None:
        user.name = data.name
    if data.phone is not None:
        user.phone = data.phone
    if data.role is not None:
        user.role = data.role.value
    if data.org_id is not None:
        user.org_id = data.org_id
    if data.is_active is not None:
        user.is_active = data.is_active

    await session.commit()
    refreshed = await repo.get_by_id(user.id)
    assert refreshed is not None
    return refreshed


async def set_active(session: AsyncSession, user_id: int, active: bool) -> User:
    return await update_user(session, user_id, UserUpdate(is_active=active))
