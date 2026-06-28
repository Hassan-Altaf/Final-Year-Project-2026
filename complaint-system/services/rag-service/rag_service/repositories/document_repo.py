from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.document import KbDocument


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, document_id: int) -> KbDocument | None:
        return await self.session.get(KbDocument, document_id)

    async def list(self, *, org_id: int | None = None) -> list[KbDocument]:
        stmt = select(KbDocument).order_by(KbDocument.created_at.desc())
        if org_id is not None:
            stmt = stmt.where(KbDocument.org_id == org_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_for_org(self, org_id: int) -> int:
        stmt = select(func.count()).select_from(KbDocument).where(KbDocument.org_id == org_id)
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_by_org(self) -> dict[int, int]:
        """Document counts grouped by organization (for the admin overview)."""
        stmt = select(KbDocument.org_id, func.count()).group_by(KbDocument.org_id)
        return {int(org_id): int(count) for org_id, count in (await self.session.execute(stmt)).all()}

    async def add(self, document: KbDocument) -> KbDocument:
        self.session.add(document)
        await self.session.flush()
        return document

    async def delete(self, document: KbDocument) -> None:
        await self.session.delete(document)
