"""Domain events for notifications + SLA escalation. Graceful + broker-optional.

Each event is published to Redis (for any subscriber) AND delivered directly to
notification-service (best-effort), so notifications work with or without a broker.
Both carry a unique `event_id` so the consumer dedupes and sends exactly once.
"""

from __future__ import annotations

from uuid import uuid4

from cs_common.events import publish_event

from ..config import get_settings
from ..models.complaint import Complaint
from ..services import clients

settings = get_settings()

COMPLAINT_CHANNEL = "events:complaint"


def _citizen(complaint: Complaint) -> dict:
    c = complaint.citizen
    return {"name": c.name, "phone": c.phone, "email": c.email}


async def _emit(payload: dict) -> None:
    """Publish to Redis and best-effort direct-deliver to notification-service."""
    await publish_event(settings.redis_url, COMPLAINT_CHANNEL, payload)
    await clients.notify(payload)


async def publish_complaint_created(complaint: Complaint) -> None:
    await _emit({
        "event": "complaint.created",
        "event_id": uuid4().hex,
        "complaint_id": complaint.complaint_id,
        "org_id": complaint.org_id,
        "type": complaint.type,
        "type_label": complaint.type_label,
        "priority": complaint.priority,
        "emergency": complaint.emergency,
        "status": complaint.status,
        "language": complaint.language,
        "citizen": _citizen(complaint),
    })


async def publish_status_changed(complaint: Complaint, from_status: str, to_status: str) -> None:
    await _emit({
        "event": "complaint.status_changed",
        "event_id": uuid4().hex,
        "complaint_id": complaint.complaint_id,
        "org_id": complaint.org_id,
        "from_status": from_status,
        "to_status": to_status,
        "priority": complaint.priority,
        "language": complaint.language,
        "citizen": _citizen(complaint),
    })


async def publish_complaint_escalated(complaint: Complaint, *, reason: str) -> None:
    await _emit({
        "event": "complaint.escalated",
        "event_id": uuid4().hex,
        "complaint_id": complaint.complaint_id,
        "org_id": complaint.org_id,
        "priority": complaint.priority,
        "to_status": complaint.status,
        "reason": reason,
        "language": complaint.language,
        "citizen": _citizen(complaint),
    })
