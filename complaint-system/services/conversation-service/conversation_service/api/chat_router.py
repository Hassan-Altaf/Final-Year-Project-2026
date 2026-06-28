"""Public citizen chatbot endpoints (no login — the gateway marks these public)."""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile

from ..core.deps import SessionDep
from ..schemas.chat import (
    ChatResponse,
    LocationRequest,
    OrganizationOut,
    PostMessageRequest,
    StartSessionRequest,
    TranscriptionResponse,
)
from ..services import clients, conversation_service, voice

router = APIRouter(tags=["chat"])


@router.get("/organizations", response_model=list[OrganizationOut], summary="List organizations")
async def organizations() -> list[OrganizationOut]:
    orgs = await clients.list_organizations()
    return [
        OrganizationOut(id=o["id"], name=o["name"], short_name=o["short_name"], domain=o["domain"])
        for o in orgs
    ]


@router.post("/sessions", response_model=ChatResponse, status_code=201, summary="Start a chat session")
async def start_session(payload: StartSessionRequest, session: SessionDep) -> ChatResponse:
    return await conversation_service.start_session(session, payload.org_id)


@router.post("/sessions/{session_id}/messages", response_model=ChatResponse, summary="Send a message")
async def post_message(session_id: str, payload: PostMessageRequest, session: SessionDep) -> ChatResponse:
    return await conversation_service.post_message(session, session_id, payload.message)


@router.post("/sessions/{session_id}/location", response_model=ChatResponse, summary="Provide a location")
async def post_location(session_id: str, payload: LocationRequest, session: SessionDep) -> ChatResponse:
    return await conversation_service.submit_location(
        session, session_id, lat=payload.lat, lng=payload.lng, method=payload.method, address=payload.address
    )


@router.post("/sessions/{session_id}/photo", response_model=ChatResponse, summary="Attach a photo (AI-verified)")
async def post_photo(session_id: str, session: SessionDep, file: UploadFile = File(...)) -> ChatResponse:
    data = await file.read()
    return await conversation_service.submit_photo(
        session, session_id, data=data, filename=file.filename or "photo", content_type=file.content_type
    )


@router.post("/transcribe", response_model=TranscriptionResponse, summary="Transcribe voice to text (Whisper)")
async def transcribe(file: UploadFile = File(...)) -> TranscriptionResponse:
    data = await file.read()
    text = await voice.transcribe(data, file.filename or "audio.webm", file.content_type)
    return TranscriptionResponse(text=text)
