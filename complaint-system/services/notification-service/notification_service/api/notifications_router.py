"""Notification endpoints."""

from __future__ import annotations

import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import StreamingResponse

from cs_common.identity import Identity, ensure_org_access

from ..core.deps import SessionDep, require_internal_caller, require_staff
from ..repositories.notification_repo import NotificationRepository
from ..schemas.notification import DispatchResult, NotificationOut
from ..services import dispatcher, event_bus

router = APIRouter(tags=["notifications"])

InternalDep = Annotated[Identity, Depends(require_internal_caller)]
StaffDep = Annotated[Identity, Depends(require_staff)]


@router.post("/internal/notify", response_model=DispatchResult, summary="Deliver a domain event (internal)")
async def internal_notify(session: SessionDep, _: InternalDep, payload: dict = Body(...)) -> DispatchResult:
    result = await dispatcher.handle_event(session, payload)
    return DispatchResult(**result)


@router.get("/history", response_model=list[NotificationOut], summary="Notification timeline for a complaint")
async def history(session: SessionDep, identity: StaffDep, complaint_id: str) -> list[NotificationOut]:
    rows = await NotificationRepository(session).list_for_complaint(complaint_id)
    if rows:
        ensure_org_access(identity, rows[0].org_id)
    return [NotificationOut.model_validate(r) for r in rows]


@router.get("/feed", response_model=list[NotificationOut], summary="Recent notifications for dashboard bell")
async def feed(session: SessionDep, identity: StaffDep, limit: int = Query(30, le=100)) -> list[NotificationOut]:
    org_id = None if identity.role == "ADMIN" else identity.org_id
    rows = await NotificationRepository(session).list_feed(org_id, limit=limit)
    return [NotificationOut.model_validate(r) for r in rows]


@router.get("/stream", summary="SSE stream of domain events (real-time dashboard)")
async def stream(identity: StaffDep) -> StreamingResponse:
    org_id = None if identity.role == "ADMIN" else identity.org_id
    q = event_bus.subscribe(org_id)

    async def gen():
        try:
            yield f"data: {json.dumps({'type': 'connected'})}\n\n"
            while True:
                try:
                    payload = await asyncio.wait_for(q.get(), timeout=25.0)
                    yield f"data: {json.dumps(payload)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            event_bus.unsubscribe(org_id, q)

    return StreamingResponse(gen(), media_type="text/event-stream")
