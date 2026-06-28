"""The structured retrieval contract consumed by the conversation service."""

from __future__ import annotations

from pydantic import BaseModel, Field


class FieldSchema(BaseModel):
    name: str
    label: str
    data_type: str
    validation: str = ""
    required: bool = True
    prompt_en: str
    prompt_ur: str
    choices: list[str] = Field(default_factory=list)


class ComplaintTypeMatch(BaseModel):
    complaint_type: str
    label: str
    description: str = ""
    priority: str = "Medium"
    emergency: bool = False
    keywords: list[str] = Field(default_factory=list)
    self_help_en: str = ""
    self_help_ur: str = ""
    fields: list[FieldSchema]
    score: float


class ContextChunk(BaseModel):
    complaint_type: str
    content: str
    score: float


class RetrieveRequest(BaseModel):
    org_id: int
    query: str = Field(min_length=1, max_length=2000)
    complaint_type: str | None = None
    top_k: int = Field(default=3, ge=1, le=20)


class RetrieveResponse(BaseModel):
    org_id: int
    query: str
    matches: list[ComplaintTypeMatch]
    context_chunks: list[ContextChunk]
