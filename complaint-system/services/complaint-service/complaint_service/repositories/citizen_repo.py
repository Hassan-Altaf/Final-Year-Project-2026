from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.citizen import Citizen


class CitizenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert_by_phone(self, *, name: str, phone: str, email: str | None) -> Citizen:
        existing = (
            await self.session.execute(select(Citizen).where(Citizen.phone == phone))
        ).scalar_one_or_none()
        if existing is not None:
            existing.name = name
            if email:
                existing.email = email
            await self.session.flush()
            return existing
        citizen = Citizen(name=name, phone=phone, email=email)
        self.session.add(citizen)
        await self.session.flush()
        return citizen
