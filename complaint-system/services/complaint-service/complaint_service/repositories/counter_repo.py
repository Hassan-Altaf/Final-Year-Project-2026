from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.counter import ComplaintCounter


class CounterRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def next_seq(self, org_id: int, year: int) -> int:
        """Atomically allocate the next per-org/year sequence number.

        Ensures the counter row exists (insert-on-conflict), then locks it
        (SELECT ... FOR UPDATE) and increments — concurrency-safe.
        """
        await self.session.execute(
            pg_insert(ComplaintCounter)
            .values(org_id=org_id, year=year, last_seq=0)
            .on_conflict_do_nothing(index_elements=["org_id", "year"])
        )
        row = (
            await self.session.execute(
                select(ComplaintCounter)
                .where(ComplaintCounter.org_id == org_id, ComplaintCounter.year == year)
                .with_for_update()
            )
        ).scalar_one()
        row.last_seq += 1
        await self.session.flush()
        return row.last_seq
