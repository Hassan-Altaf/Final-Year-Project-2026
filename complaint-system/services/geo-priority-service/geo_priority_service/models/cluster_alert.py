"""CLUSTER_ALERT — an area incident inferred from 3+ nearby complaints (FR-22).

Matches the data-dictionary entity: a cluster of related complaints to one
organization, within a radius, in a time window. `complaint_ids` (a convenience
beyond the dictionary) records the members so the dashboard can list them.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, utcnow


class ClusterAlert(Base):
    __tablename__ = "cluster_alert"
    __table_args__ = (
        CheckConstraint("complaint_count >= 3", name="complaint_count_min"),
    )

    cluster_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    center_lat: Mapped[float] = mapped_column(Numeric(10, 8), nullable=False)
    center_lng: Mapped[float] = mapped_column(Numeric(11, 8), nullable=False)
    radius_m: Mapped[int] = mapped_column(Integer, nullable=False, default=500, server_default="500")
    complaint_count: Mapped[int] = mapped_column(Integer, nullable=False)
    complaint_ids: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default="[]")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
