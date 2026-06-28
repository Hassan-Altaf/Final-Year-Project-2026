from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class StatusUpdate(BaseModel):
    to_status: str
    note: str | None = Field(default=None, max_length=500)


class StatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    from_status: str | None = None
    to_status: str
    note: str | None = None
    changed_by: str | None = None
    created_at: datetime


class BulkStatusUpdate(BaseModel):
    complaint_ids: list[str] = Field(min_length=1, max_length=100)
    to_status: str
    note: str | None = Field(default=None, max_length=500)


class BulkStatusResult(BaseModel):
    updated: int
    failed: list[str] = []
