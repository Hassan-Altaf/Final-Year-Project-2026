"""Complaint ID generation: ORG-YYYY-NNNNN (FR-16), concurrency-safe."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.counter_repo import CounterRepository


def format_complaint_id(short_name: str, year: int, seq: int) -> str:
    """ORG-YYYY-NNNNN, e.g. format_complaint_id('LESCO', 2026, 1) -> 'LESCO-2026-00001'."""
    return f"{short_name}-{year}-{seq:05d}"


async def generate_complaint_id(session: AsyncSession, org_id: int, short_name: str) -> str:
    year = datetime.now(timezone.utc).year
    seq = await CounterRepository(session).next_seq(org_id, year)
    return format_complaint_id(short_name, year, seq)
