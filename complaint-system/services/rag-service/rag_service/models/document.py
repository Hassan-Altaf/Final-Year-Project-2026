from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin

# Document indexing lifecycle states.
DOC_STATUSES = ("PENDING", "INDEXED", "FAILED")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class KbDocument(Base, TimestampMixin):
    """A knowledge-base document uploaded for an organization.

    `org_id` references the ORGANIZATION owned by auth-service; intentionally not
    a DB foreign key (microservice boundary).
    """

    __tablename__ = "kb_document"

    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Python-side default/onupdate so the value is always present on the instance
    # (a server-side onupdate would be expired after UPDATE → async lazy-load error).
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        onupdate=_utcnow,
        server_default=func.now(),
        nullable=False,
    )
