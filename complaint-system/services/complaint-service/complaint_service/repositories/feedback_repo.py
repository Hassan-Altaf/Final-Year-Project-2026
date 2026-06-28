from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.feedback import Feedback


class FeedbackRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_for_complaint(self, complaint_id: str) -> Feedback | None:
        stmt = select(Feedback).where(Feedback.complaint_id == complaint_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def add(self, feedback: Feedback) -> Feedback:
        self.session.add(feedback)
        await self.session.flush()
        return feedback
