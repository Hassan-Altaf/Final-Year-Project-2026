"""NOTIFICATION — one delivery attempt of one message to one recipient on one channel."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import CHANNELS, STATUSES, Base, TimestampMixin


class Notification(Base, TimestampMixin):
    __tablename__ = "notification"
    __table_args__ = (
        CheckConstraint("channel IN ('" + "','".join(CHANNELS) + "')", name="channel_valid"),
        CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="status_valid"),
        # One row per (event, recipient, channel) — backstops idempotent delivery.
        UniqueConstraint("event_id", "recipient", "channel", name="uq_notification_event_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # The originating domain event (used to dedupe redelivery / direct+broker paths).
    event_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    complaint_id: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    # Denormalized for RBAC (officer same-org / admin) without a cross-service lookup.
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    recipient: Mapped[str] = mapped_column(String(160), nullable=False)
    channel: Mapped[str] = mapped_column(String(10), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    language: Mapped[str] = mapped_column(String(5), nullable=False, default="en")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
