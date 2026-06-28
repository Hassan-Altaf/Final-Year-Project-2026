from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.admin_audit import AdminAuditLog


class AdminAuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def add(self, entry: AdminAuditLog) -> AdminAuditLog:
        self.session.add(entry)
        return entry

    async def list(
        self, *, action: str | None = None, org_id: int | None = None, limit: int = 200
    ) -> list[AdminAuditLog]:
        stmt = select(AdminAuditLog).order_by(AdminAuditLog.id.desc())
        if action:
            stmt = stmt.where(AdminAuditLog.action == action)
        if org_id is not None:
            stmt = stmt.where(AdminAuditLog.org_id == org_id)
        stmt = stmt.limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())
