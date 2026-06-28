from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, utcnow

# Conversation lifecycle.
SESSION_STATUSES = ("ACTIVE", "COMPLETED", "ABANDONED")
# Engine stages.
STAGES = ("SELECT_TYPE", "COLLECT", "CONFIRM", "DONE")


class ConversationSession(Base, TimestampMixin):
    __tablename__ = "session"

    # UUID string id — exposed to unauthenticated clients (not a guessable int).
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(2), nullable=False, default="en")
    complaint_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    stage: Mapped[str] = mapped_column(String(20), nullable=False, default="SELECT_TYPE")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    collected: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
        nullable=False,
    )
