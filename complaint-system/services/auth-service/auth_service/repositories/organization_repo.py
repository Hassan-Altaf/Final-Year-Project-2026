from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.organization import Organization


class OrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, org_id: int) -> Organization | None:
        return await self.session.get(Organization, org_id)

    async def get_by_short_name(self, short_name: str) -> Organization | None:
        result = await self.session.execute(
            select(Organization).where(Organization.short_name == short_name)
        )
        return result.scalar_one_or_none()

    async def list(self) -> list[Organization]:
        result = await self.session.execute(select(Organization).order_by(Organization.name))
        return list(result.scalars().all())

    async def add(self, org: Organization) -> Organization:
        self.session.add(org)
        await self.session.flush()
        return org
