from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import PRIORITIES, STATUSES, Base, TimestampMixin, utcnow
from .citizen import Citizen


class Complaint(Base, TimestampMixin):
    __tablename__ = "complaint"
    __table_args__ = (
        CheckConstraint("status IN ('" + "','".join(STATUSES) + "')", name="status_valid"),
        CheckConstraint("priority IN ('" + "','".join(PRIORITIES) + "')", name="priority_valid"),
    )

    # ORG-YYYY-NNNNN, e.g. LESCO-2026-00001
    complaint_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    citizen_id: Mapped[int] = mapped_column(
        ForeignKey("complaint.citizen.citizen_id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Plain reference to the organization owned by auth-service (no cross-service FK).
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    type_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    # Language the complaint was filed in ('en' | 'ur') — drives bilingual notifications.
    language: Mapped[str] = mapped_column(String(5), nullable=False, default="en", server_default="en")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Submitted")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="Medium")
    emergency: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    # Location — lat/lng/method nullable now (the later location phase fills GPS);
    # the chat's text address is stored in location_address.
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 8), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(11, 8), nullable=True)
    location_method: Mapped[str | None] = mapped_column(String(10), nullable=True)
    location_address: Mapped[str | None] = mapped_column(Text, nullable=True)

    photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # AI relevance verdict from the chat: True=relevant, False=not relevant, NULL=unverified.
    photo_verified: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    cluster_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    # Assigned field team (FR-24) — denormalized name for fast listing/detail.
    assigned_team_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    assigned_team_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # SLA deadlines derived from the final priority at creation (cs_common.sla),
    # recomputed if a cluster bump raises the priority. Nullable for legacy rows.
    response_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Stamped when the complaint first transitions to Resolved (analytics: resolution time + SLA met).
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Random per-complaint token gating the PII-bearing official PDF (privacy fix).
    access_token: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Collected field answers: list of {name, label, value}.
    fields: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default="[]")
    pdf_path: Mapped[str | None] = mapped_column(String(255), nullable=True)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now(), nullable=False
    )

    citizen: Mapped[Citizen] = relationship(lazy="joined")
