from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.password_reset import PasswordResetToken


class PasswordResetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    async def create(self, user_id: int, *, hours: int = 2) -> str:
        raw = secrets.token_urlsafe(32)
        self.session.add(PasswordResetToken(
            user_id=user_id,
            token_hash=self.hash_token(raw),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=hours),
        ))
        await self.session.flush()
        return raw

    async def consume(self, raw_token: str) -> int | None:
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == self.hash_token(raw_token),
            PasswordResetToken.used.is_(False),
            PasswordResetToken.expires_at > datetime.now(timezone.utc),
        )
        row = (await self.session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        row.used = True
        return row.user_id
