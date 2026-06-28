"""Domain event publishing for the auth-service (degrades gracefully)."""

from __future__ import annotations

from cs_common.events import publish_event

from ..config import get_settings
from ..models.user import User

settings = get_settings()

USER_EVENTS_CHANNEL = "events:user"


async def publish_user_created(user: User) -> None:
    await publish_event(
        settings.redis_url,
        USER_EVENTS_CHANNEL,
        {
            "event": "user.created",
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "org_id": user.org_id,
        },
    )
