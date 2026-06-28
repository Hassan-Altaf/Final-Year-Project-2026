from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.session import ConversationSession


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, session_id: str) -> ConversationSession | None:
        return await self.session.get(ConversationSession, session_id)

    async def add(self, convo: ConversationSession) -> ConversationSession:
        self.session.add(convo)
        await self.session.flush()
        return convo
