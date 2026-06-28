from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.status_history import StatusHistory


class StatusRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def add(
        self,
        *,
        complaint_id: str,
        from_status: str | None,
        to_status: str,
        note: str | None = None,
        changed_by: str | None = None,
    ) -> StatusHistory:
        entry = StatusHistory(
            complaint_id=complaint_id,
            from_status=from_status,
            to_status=to_status,
            note=note,
            changed_by=changed_by,
        )
        self.session.add(entry)
        return entry

    async def list_for(self, complaint_id: str) -> list[StatusHistory]:
        stmt = (
            select(StatusHistory)
            .where(StatusHistory.complaint_id == complaint_id)
            .order_by(StatusHistory.id)
        )
        return list((await self.session.execute(stmt)).scalars().all())
