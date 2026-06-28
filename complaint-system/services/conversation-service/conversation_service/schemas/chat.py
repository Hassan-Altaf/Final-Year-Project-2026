from __future__ import annotations

from pydantic import BaseModel, Field


class OrganizationOut(BaseModel):
    id: int
    name: str
    short_name: str
    domain: str


class StartSessionRequest(BaseModel):
    org_id: int


class PostMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class LocationRequest(BaseModel):
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    method: str = "gps"  # 'gps' | 'pin' | 'manual'
    address: str | None = None


class TranscriptionResponse(BaseModel):
    text: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatResponse(BaseModel):
    session_id: str
    org_id: int
    language: str
    stage: str
    status: str
    complaint_type: str | None = None
    priority: str | None = None
    finished: bool
    # Assistant messages produced this turn (the client appends them to the thread).
    messages: list[ChatMessage]
    # Collected fields (public subset) — populated for the summary/confirmation.
    collected: dict | None = None
    # Field-collection progress for the UI ({"collected": n, "total": m}).
    field_progress: dict | None = None
    # Populated once the complaint is created (citizen "confirm").
    complaint_id: str | None = None
    pdf_url: str | None = None
    # What input the UI should render next: 'text' | 'location' | 'photo' | 'duplicate' | 'confirm'.
    expects: str = "text"
    # Structured complaint summary, set at the confirmation step (rendered as a card).
    summary: dict | None = None
    # Photo AI-verification verdict (set on a photo upload turn).
    photo_verdict: dict | None = None
    # Existing-complaint match shown at the duplicate-warning step (FR-13).
    duplicate: dict | None = None
