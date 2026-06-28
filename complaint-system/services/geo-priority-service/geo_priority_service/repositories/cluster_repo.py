from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.cluster_alert import ClusterAlert


class ClusterRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, cluster_id: int) -> ClusterAlert | None:
        return await self.session.get(ClusterAlert, cluster_id)

    async def add(self, alert: ClusterAlert) -> ClusterAlert:
        self.session.add(alert)
        await self.session.flush()
        return alert

    async def list_active(self, org_id: int) -> list[ClusterAlert]:
        stmt = (
            select(ClusterAlert)
            .where(ClusterAlert.org_id == org_id, ClusterAlert.resolved.is_(False))
            .order_by(ClusterAlert.detected_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_all_active(self) -> list[ClusterAlert]:
        stmt = (
            select(ClusterAlert)
            .where(ClusterAlert.resolved.is_(False))
            .order_by(ClusterAlert.detected_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_for_org(self, org_id: int) -> list[ClusterAlert]:
        stmt = (
            select(ClusterAlert)
            .where(ClusterAlert.org_id == org_id)
            .order_by(ClusterAlert.resolved.is_(True), ClusterAlert.detected_at.desc())
        )
        return list((await self.session.execute(stmt)).scalars().all())
