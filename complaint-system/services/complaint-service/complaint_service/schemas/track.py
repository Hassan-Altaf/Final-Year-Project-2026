from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class TimelineItem(BaseModel):
    status: str
    note: str | None = None
    at: datetime


class TrackResponse(BaseModel):
    """Public status timeline only — no citizen/contact details (FR-19)."""

    complaint_id: str
    status: str
    priority: str
    created_at: datetime
    timeline: list[TimelineItem]
    # Tokenised PDF link (the token gates the PII-bearing PDF; the timeline stays public).
    pdf_url: str | None = None
    # Whether the citizen has already left resolution feedback (FR-27).
    feedback_submitted: bool = False
