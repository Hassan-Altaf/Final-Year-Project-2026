from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.notification import Notification


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def event_processed(self, event_id: str) -> bool:
        """True if this event already produced notifications (idempotent dedupe)."""
        stmt = select(func.count()).select_from(Notification).where(Notification.event_id == event_id)
        return (await self.session.scalar(stmt)) > 0

    def add(self, notification: Notification) -> Notification:
        self.session.add(notification)
        return notification

    async def list_for_complaint(self, complaint_id: str) -> list[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.complaint_id == complaint_id)
            .order_by(Notification.created_at)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_feed(self, org_id: int | None, *, limit: int = 30) -> list[Notification]:
        stmt = select(Notification).order_by(Notification.created_at.desc()).limit(limit)
        if org_id is not None:
            stmt = stmt.where(Notification.org_id == org_id)
        return list((await self.session.execute(stmt)).scalars().all())
