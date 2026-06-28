from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.audit import KbAuditLog


class AuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        *,
        org_id: int,
        action: str,
        document_id: int | None = None,
        actor_id: int | None = None,
        actor_role: str | None = None,
        detail: str | None = None,
    ) -> KbAuditLog:
        entry = KbAuditLog(
            org_id=org_id,
            action=action,
            document_id=document_id,
            actor_id=actor_id,
            actor_role=actor_role,
            detail=detail,
        )
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def list_for_org(self, org_id: int, limit: int = 50) -> list[KbAuditLog]:
        stmt = (
            select(KbAuditLog)
            .where(KbAuditLog.org_id == org_id)
            .order_by(KbAuditLog.id.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all(self, limit: int = 200) -> list[KbAuditLog]:
        stmt = select(KbAuditLog).order_by(KbAuditLog.id.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars().all())
