from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    title: str
    source_filename: str | None = None
    content_type: str | None = None
    char_count: int
    chunk_count: int
    status: str
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class IndexStats(BaseModel):
    org_id: int
    documents: int
    chunks: int
    vectors: int
    indexed: bool


class ReindexResult(BaseModel):
    org_id: int
    chunks: int


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    action: str
    document_id: int | None = None
    actor_id: int | None = None
    actor_role: str | None = None
    detail: str | None = None
    created_at: datetime
