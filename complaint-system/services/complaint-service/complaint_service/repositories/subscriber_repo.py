from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.subscriber import Subscriber


class SubscriberRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, complaint_id: str, phone: str) -> Subscriber | None:
        stmt = select(Subscriber).where(
            Subscriber.complaint_id == complaint_id, Subscriber.phone == phone
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_for(self, complaint_id: str) -> list[Subscriber]:
        stmt = select(Subscriber).where(Subscriber.complaint_id == complaint_id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def subscribe(self, *, complaint_id: str, phone: str, name: str | None) -> tuple[Subscriber, bool]:
        """Idempotent: returns (subscriber, created). created=False if already subscribed."""
        existing = await self.get(complaint_id, phone)
        if existing is not None:
            return existing, False
        sub = Subscriber(complaint_id=complaint_id, phone=phone, name=name)
        self.session.add(sub)
        await self.session.flush()
        return sub, True
