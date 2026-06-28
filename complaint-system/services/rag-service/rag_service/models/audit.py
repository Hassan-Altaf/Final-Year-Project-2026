from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin

# Knowledge-base actions recorded for the audit log (FR-30).
AUDIT_ACTIONS = ("UPLOAD", "DELETE", "REINDEX")


class KbAuditLog(Base, TimestampMixin):
    """Audit trail of knowledge-base changes (FR-30)."""

    __tablename__ = "kb_audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    document_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor_role: Mapped[str | None] = mapped_column(String(20), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(500), nullable=True)
