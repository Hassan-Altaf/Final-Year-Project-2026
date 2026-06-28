from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: str
    complaint_id: str | None = None
    org_id: int
    recipient: str
    channel: str
    event_type: str
    language: str
    content: str
    status: str
    attempts: int
    error: str | None = None
    created_at: datetime


class DispatchResult(BaseModel):
    processed: bool = False
    skipped: bool = False
    reason: str | None = None
    event: str | None = None
    notifications: int | None = None
