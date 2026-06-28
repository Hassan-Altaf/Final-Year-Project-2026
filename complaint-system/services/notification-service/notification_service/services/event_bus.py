"""In-process event bus for real-time dashboard updates (SSE)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

# org_id -> list of subscriber queues (0 = admin / all-orgs feed)
_subscribers: dict[int, list[asyncio.Queue[dict[str, Any]]]] = {}


def subscribe(org_id: int | None) -> asyncio.Queue[dict[str, Any]]:
    key = org_id or 0
    q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=64)
    _subscribers.setdefault(key, []).append(q)
    return q


def unsubscribe(org_id: int | None, q: asyncio.Queue[dict[str, Any]]) -> None:
    key = org_id or 0
    subs = _subscribers.get(key, [])
    if q in subs:
        subs.remove(q)
    if not subs and key in _subscribers:
        del _subscribers[key]


async def publish(org_id: int, payload: dict[str, Any]) -> None:
    """Fan-out to org-specific subscribers and admin (key 0) listeners."""
    data = json.loads(json.dumps(payload, default=str))
    for key in {org_id, 0}:
        for q in list(_subscribers.get(key, [])):
            try:
                q.put_nowait(data)
            except asyncio.QueueFull:
                pass
