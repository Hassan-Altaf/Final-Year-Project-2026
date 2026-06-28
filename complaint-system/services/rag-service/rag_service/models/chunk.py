from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin


class KbChunk(Base, TimestampMixin):
    """One indexed entry per complaint type.

    `content` is the searchable text that gets embedded; `field_schema` holds the
    full structured schema (fields with type/validation/required/prompts) that the
    retrieval endpoint returns to the conversation service.
    """

    __tablename__ = "kb_chunk"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("rag.kb_document.id", ondelete="CASCADE"), nullable=False, index=True
    )
    org_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    complaint_type: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Full structured schema for this complaint type (see kb_parser.build_schema).
    field_schema: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
