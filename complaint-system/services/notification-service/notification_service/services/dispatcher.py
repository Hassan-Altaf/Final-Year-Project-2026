"""Turn a domain event into notifications: pick recipients + channels, render the
bilingual message, send (or mock), and persist a NOTIFICATION row for each.

Idempotent: an event whose id already produced rows is skipped, so the Redis
consumer and the direct /internal/notify call never double-send.
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.notification import Notification
from ..repositories.notification_repo import NotificationRepository
from . import clients, providers, templates

logger = logging.getLogger("cs.notification.dispatcher")

# A planned delivery: (recipient, channel, subject, body).
Target = tuple[str, str, str, str]


def _ctx(payload: dict) -> dict:
    return {
        "cid": payload.get("complaint_id", ""),
        "type_label": payload.get("type_label") or payload.get("type") or "complaint",
        "priority": payload.get("priority", ""),
        "to_status": payload.get("to_status", ""),
        "count": payload.get("complaint_count", ""),
        "org_id": payload.get("org_id", ""),
    }


def _citizen_targets(event: str, payload: dict, ctx: dict, lang: str) -> list[Target]:
    citizen = payload.get("citizen") or {}
    subject, body = templates.citizen_message(event, lang, ctx)
    targets: list[Target] = []
    if citizen.get("phone"):
        targets.append((citizen["phone"], "sms", subject, body))
    if citizen.get("email"):
        targets.append((citizen["email"], "email", subject, body))
    return targets


async def _targets(event: str, payload: dict, ctx: dict, lang: str) -> list[Target]:
    if event == "complaint.created":
        return _citizen_targets(event, payload, ctx, lang)

    if event == "complaint.status_changed":
        targets = _citizen_targets(event, payload, ctx, lang)
        subject, body = templates.citizen_message(event, lang, ctx)
        for sub in await clients.get_subscribers(payload.get("complaint_id", "")):
            if sub.get("phone"):
                targets.append((sub["phone"], "sms", subject, body))
        return targets

    if event == "complaint.escalated":
        targets = _citizen_targets(event, payload, ctx, lang)
        o_subject, o_body = templates.officer_message(event, ctx)
        for officer in await clients.get_officers(int(payload.get("org_id") or 0)):
            if officer.get("email"):
                targets.append((officer["email"], "email", o_subject, o_body))
        return targets

    if event == "cluster.detected":
        o_subject, o_body = templates.officer_message(event, ctx)
        return [
            (officer["email"], "email", o_subject, o_body)
            for officer in await clients.get_officers(int(payload.get("org_id") or 0))
            if officer.get("email")
        ]

    if event == "auth.password_reset":
        email = payload.get("email", "")
        link = payload.get("reset_link", "")
        subject = "Reset your Citizen Portal password"
        body = f"Click to reset your password: {link}\nThis link expires in 2 hours."
        return [(email, "email", subject, body)] if email else []

    return []


async def handle_event(session: AsyncSession, payload: dict) -> dict:
    event = payload.get("event")
    event_id = payload.get("event_id")
    if not event or not event_id:
        return {"skipped": True, "reason": "missing event or event_id"}

    repo = NotificationRepository(session)
    if await repo.event_processed(event_id):
        return {"skipped": True, "reason": "duplicate", "event_id": event_id}

    lang = payload.get("language", "en")
    ctx = _ctx(payload)
    targets = await _targets(event, payload, ctx, lang)

    sent = 0
    for recipient, channel, subject, body in targets:
        status, attempts, error = await providers.send(channel, recipient, subject, body)
        repo.add(Notification(
            event_id=event_id,
            complaint_id=payload.get("complaint_id"),
            org_id=int(payload.get("org_id") or 0),
            recipient=recipient,
            channel=channel,
            event_type=event,
            language=lang,
            content=body,
            status=status,
            attempts=attempts,
            error=error,
        ))
        sent += 1

    await session.commit()
    logger.info("dispatched event=%s event_id=%s notifications=%s", event, event_id, sent)

    # Real-time dashboard feed
    from . import event_bus
    await event_bus.publish(
        int(payload.get("org_id") or 0),
        {"event": event, "event_id": event_id, "complaint_id": payload.get("complaint_id"), "org_id": payload.get("org_id")},
    )

    return {"processed": True, "event": event, "notifications": sent}
