from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.chunk import KbChunk


class ChunkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_many(self, chunks: list[KbChunk]) -> None:
        self.session.add_all(chunks)
        await self.session.flush()

    async def list_by_org(self, org_id: int) -> list[KbChunk]:
        """All entries for an org, ordered deterministically (for index rebuild)."""
        stmt = (
            select(KbChunk)
            .where(KbChunk.org_id == org_id)
            .order_by(KbChunk.document_id, KbChunk.ordinal)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_for_org(self, org_id: int) -> int:
        stmt = select(func.count()).select_from(KbChunk).where(KbChunk.org_id == org_id)
        return int((await self.session.execute(stmt)).scalar_one())

    async def get_by_ids(self, chunk_ids: list[int]) -> list[KbChunk]:
        if not chunk_ids:
            return []
        result = await self.session.execute(select(KbChunk).where(KbChunk.id.in_(chunk_ids)))
        return list(result.scalars().all())

    async def get_by_type(self, org_id: int, complaint_type: str) -> KbChunk | None:
        stmt = (
            select(KbChunk)
            .where(KbChunk.org_id == org_id, KbChunk.complaint_type == complaint_type)
            .order_by(KbChunk.id.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()
