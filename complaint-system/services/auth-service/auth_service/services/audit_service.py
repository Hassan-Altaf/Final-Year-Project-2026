"""Admin-action audit logging (FR-30)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.admin_audit import AdminAuditLog
from ..models.user import User
from ..repositories.admin_audit_repo import AdminAuditRepository


async def record(
    session: AsyncSession,
    *,
    actor: User,
    action: str,
    target_type: str,
    target_id: str | None = None,
    org_id: int | None = None,
    detail: str | None = None,
) -> None:
    """Append an admin-action audit entry and commit it."""
    AdminAuditRepository(session).add(
        AdminAuditLog(
            actor_id=actor.id,
            actor_role=actor.role,
            action=action,
            target_type=target_type,
            target_id=target_id,
            org_id=org_id,
            detail=detail,
        )
    )
    await session.commit()


async def list_logs(
    session: AsyncSession, *, action: str | None = None, org_id: int | None = None, limit: int = 200
) -> list[AdminAuditLog]:
    return await AdminAuditRepository(session).list(action=action, org_id=org_id, limit=limit)
