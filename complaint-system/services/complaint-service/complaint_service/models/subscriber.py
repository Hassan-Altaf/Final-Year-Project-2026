"""Citizen subscriptions to an EXISTING complaint's updates.

Created when a citizen chooses to follow a duplicate they were warned about
(instead of filing a new complaint). No new complaint record is created in that
case — just a (complaint_id, phone) subscription used by notifications later.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class Subscriber(Base, TimestampMixin):
    __tablename__ = "subscriber"
    __table_args__ = (UniqueConstraint("complaint_id", "phone", name="uq_subscriber_complaint_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    complaint_id: Mapped[str] = mapped_column(
        ForeignKey("complaint.complaint.complaint_id", ondelete="CASCADE"), nullable=False, index=True
    )
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)
