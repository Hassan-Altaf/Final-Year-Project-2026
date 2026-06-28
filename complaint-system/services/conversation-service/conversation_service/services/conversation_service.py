"""Orchestration: session lifecycle + message handling (persistence + engine)."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.errors import NotFoundError

from ..models.session import ConversationSession
from ..repositories.message_repo import MessageRepository
from ..repositories.session_repo import SessionRepository
from ..schemas.chat import ChatMessage, ChatResponse
from . import clients, engine, photo
from .llm import get_llm


import logging

logger = logging.getLogger("cs.conversation")

# Submission result messages (bilingual).
_SUBMIT_T: dict[str, dict[str, str]] = {
    "success": {
        "en": "✅ Your complaint is registered. Complaint ID: {cid} (priority: {priority}). "
        "You can download the official PDF and track the status anytime using this ID.",
        "ur": "✅ Aapki shikayat darj ho gayi. Complaint ID: {cid} (priority: {priority}). "
        "Is ID se aap official PDF download aur status track kar sakte hain.",
    },
    "failed": {
        "en": "Sorry, I couldn't register your complaint right now ({err}). "
        "Please type 'confirm' to try again, or 'cancel' to discard.",
        "ur": "Maazrat, abhi aapki shikayat darj nahi ho saki ({err}). "
        "Dobara koshish ke liye 'confirm' likhein, ya 'cancel'.",
    },
}


def _build_complaint_payload(convo: ConversationSession) -> dict:
    schema = convo.collected.get("_schema", {})
    answers = []
    for field in schema.get("fields", []):
        name = field["name"]
        if name in ("contact_name", "contact_phone") or name not in convo.collected:
            continue
        answers.append(
            {"name": name, "label": field.get("label_en") or name, "value": str(convo.collected[name])}
        )
    return {
        "org_id": convo.org_id,
        "type": convo.complaint_type,
        "type_label": schema.get("label_en"),
        "priority": convo.priority or "Medium",
        "description": convo.collected.get("description", ""),
        "emergency": bool(schema.get("emergency")),
        "language": convo.language or "en",
        "citizen": {
            "name": convo.collected.get("contact_name", ""),
            "phone": convo.collected.get("contact_phone", ""),
            "email": None,
        },
        "fields": answers,
        # Location + photo captured in the dedicated steps.
        "latitude": convo.collected.get("_lat"),
        "longitude": convo.collected.get("_lng"),
        "location_method": convo.collected.get("_location_method"),
        "location_address": convo.collected.get("_location_address"),
        "photo_path": convo.collected.get("_photo_path"),
        "photo_verified": convo.collected.get("_photo_verified"),
    }


async def _maybe_duplicate(convo: ConversationSession) -> list[str] | None:
    """Run the submit-time duplicate check (FR-13). Returns the warning replies if a
    duplicate is found (and moves to DUPLICATE_CHECK); None to proceed with submission.

    Skipped for emergencies (the gas-leak Critical path is never delayed) and when no
    GPS coordinates were captured (duplicate detection is geospatial)."""
    schema = convo.collected.get("_schema", {})
    if bool(schema.get("emergency")):
        return None
    lat, lng = convo.collected.get("_lat"), convo.collected.get("_lng")
    if lat is None or lng is None:
        return None
    result = await clients.check_duplicate(convo.org_id, convo.complaint_type or "", lat, lng)
    if result and result.get("is_duplicate") and result.get("match"):
        convo.collected = {**convo.collected, "_dup": result["match"]}
        convo.stage = "DUPLICATE_CHECK"
        return engine.duplicate_messages(convo)
    return None


async def _subscribe_existing(convo: ConversationSession) -> list[str]:
    """Subscribe the citizen to the duplicate they chose to follow (no new complaint)."""
    match = convo.collected.get("_dup") or {}
    cid = match.get("complaint_id")
    phone = convo.collected.get("contact_phone", "")
    if cid:
        await clients.subscribe_complaint(cid, phone, name=convo.collected.get("contact_name"))
    convo.stage = "DONE"
    convo.status = "COMPLETED"
    convo.collected = {
        **convo.collected,
        "_complaint_id": cid,
        "_pdf_url": f"/api/complaints/{cid}/pdf" if cid else None,
    }
    return engine.subscribed_message(convo, cid or "")


async def _advance_submission(convo: ConversationSession, replies: list[str]) -> list[str]:
    """After the engine runs, drive the transient SUBMITTING / SUBSCRIBING stages."""
    if convo.stage == "SUBMITTING":
        if not convo.collected.get("_dup_decided"):
            gated = await _maybe_duplicate(convo)
            if gated is not None:
                return gated
        return await _submit_complaint(convo)
    if convo.stage == "SUBSCRIBING":
        return await _subscribe_existing(convo)
    return replies


async def _submit_complaint(convo: ConversationSession) -> list[str]:
    """Create the real complaint; on success finalize the session. Returns replies."""
    lang = convo.language
    try:
        result = await clients.create_complaint(_build_complaint_payload(convo))
    except Exception as exc:  # noqa: BLE001 - keep the chat usable, allow retry
        logger.warning("complaint_create_failed session=%s error=%s", convo.id, exc)
        convo.stage = "CONFIRM"  # let the citizen retry
        return [_SUBMIT_T["failed"][lang].format(err="service unavailable")]

    convo.stage = "DONE"
    convo.status = "COMPLETED"
    convo.collected = {
        **convo.collected,
        "_complaint_id": result["complaint_id"],
        "_pdf_url": result.get("pdf_url"),
    }
    replies = [
        _SUBMIT_T["success"][lang].format(cid=result["complaint_id"], priority=result.get("priority", convo.priority))
    ]
    if result.get("safety_instructions"):
        replies.insert(0, f"⚠️ {result['safety_instructions']}")
    return replies


def _response(
    convo: ConversationSession, new_messages: list[str], photo_verdict: dict | None = None
) -> ChatResponse:
    finished = convo.status != "ACTIVE"
    public_collected = (
        {k: v for k, v in convo.collected.items() if not k.startswith("_")} if finished else None
    )
    done, total = engine.field_progress(convo)
    duplicate = convo.collected.get("_dup") if convo.stage == "DUPLICATE_CHECK" else None
    summary = engine.build_summary(convo, convo.language) if convo.stage == "CONFIRM" else None
    return ChatResponse(
        session_id=convo.id,
        org_id=convo.org_id,
        language=convo.language,
        stage=convo.stage,
        status=convo.status,
        complaint_type=convo.complaint_type,
        priority=convo.priority,
        finished=finished,
        messages=[ChatMessage(role="assistant", content=m) for m in new_messages],
        collected=public_collected,
        field_progress={"collected": done, "total": total} if total else None,
        complaint_id=convo.collected.get("_complaint_id"),
        pdf_url=convo.collected.get("_pdf_url"),
        expects=engine.expects_for(convo),
        summary=summary,
        photo_verdict=photo_verdict,
        duplicate=duplicate,
    )


async def start_session(db: AsyncSession, org_id: int) -> ChatResponse:
    org = await clients.get_organization(org_id)
    if org is None:
        raise NotFoundError("Organization not found.")

    convo = ConversationSession(
        id=uuid4().hex,
        org_id=org_id,
        domain=org["domain"],
        language="en",
        stage="SELECT_TYPE",
        status="ACTIVE",
        collected={"_org_short": org["short_name"], "_org_name": org["name"]},
    )
    await SessionRepository(db).add(convo)

    messages = MessageRepository(db)
    greeting = engine.greeting(convo)
    for text in greeting:
        messages.add(session_id=convo.id, role="assistant", content=text)
    await db.commit()
    return _response(convo, greeting)


async def post_message(db: AsyncSession, session_id: str, text: str) -> ChatResponse:
    convo = await SessionRepository(db).get(session_id)
    if convo is None:
        raise NotFoundError("Conversation session not found.")

    messages = MessageRepository(db)
    messages.add(session_id=session_id, role="user", content=text)

    replies = await engine.process(
        convo, text, llm=get_llm(), retrieve_fn=clients.retrieve_schema
    )
    # The engine hands off via transient stages (SUBMITTING / SUBSCRIBING); the
    # orchestrator runs the duplicate gate and the real complaint creation here.
    replies = await _advance_submission(convo, replies)

    for reply in replies:
        messages.add(session_id=session_id, role="assistant", content=reply)

    await db.commit()
    return _response(convo, replies)


async def submit_location(
    db: AsyncSession, session_id: str, *, lat: float | None, lng: float | None, method: str, address: str | None
) -> ChatResponse:
    convo = await SessionRepository(db).get(session_id)
    if convo is None:
        raise NotFoundError("Conversation session not found.")
    if convo.status != "ACTIVE" or convo.stage != "LOCATION":
        return _response(convo, [])

    # Resolve an address server-side if the client didn't provide one.
    if not address and lat is not None and lng is not None:
        geo = await clients.reverse_geocode(lat, lng)
        if geo:
            address = geo.get("address") or geo.get("display_name")

    messages = MessageRepository(db)
    messages.add(session_id=session_id, role="user", content=f"📍 {address or 'Location shared'}")
    replies = engine.set_location(convo, lat=lat, lng=lng, method=method, address=address)
    for reply in replies:
        messages.add(session_id=session_id, role="assistant", content=reply)
    await db.commit()
    return _response(convo, replies)


async def submit_photo(
    db: AsyncSession, session_id: str, *, data: bytes, filename: str, content_type: str | None
) -> ChatResponse:
    convo = await SessionRepository(db).get(session_id)
    if convo is None:
        raise NotFoundError("Conversation session not found.")
    if convo.status != "ACTIVE" or convo.stage != "PHOTO":
        return _response(convo, [])

    path = photo.store_photo(session_id, data, content_type)  # validates (raises on bad file)
    schema = convo.collected.get("_schema", {})
    label = schema.get("label_en") or convo.complaint_type or "complaint"
    verdict = await photo.verify_photo(data, content_type, label)

    messages = MessageRepository(db)
    messages.add(session_id=session_id, role="user", content="📷 Photo attached")
    replies = engine.set_photo(convo, photo_path=path, verified=verdict.get("verified"))
    for reply in replies:
        messages.add(session_id=session_id, role="assistant", content=reply)
    await db.commit()
    return _response(convo, replies, photo_verdict=verdict)
