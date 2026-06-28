"""Internal service-to-service endpoints (X-Internal-Key only; never via gateway).

geo-priority-service uses these to read complaints for duplicate/cluster analysis
and to flag/raise cluster members; conversation-service uses the subscribe endpoint
when a citizen follows a duplicate instead of filing a new complaint.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from cs_common.identity import Identity

from ..core.deps import SessionDep, require_internal_caller
from ..schemas.complaint import (
    ClusterPatchIn,
    ComplaintGeoOut,
    EscalateResult,
    OverdueComplaint,
    SubscribeIn,
    SubscribeOut,
    SubscriberInfo,
)
from ..services import complaint_service

router = APIRouter(prefix="/internal", tags=["internal"])

InternalDep = Annotated[Identity, Depends(require_internal_caller)]


@router.get("/overdue", response_model=list[OverdueComplaint], summary="Complaints past resolution SLA (internal)")
async def overdue(session: SessionDep, _: InternalDep) -> list[OverdueComplaint]:
    return await complaint_service.list_overdue(session)


@router.post(
    "/complaints/{complaint_id}/escalate", response_model=EscalateResult, summary="Auto-escalate (internal)"
)
async def escalate(
    complaint_id: str, session: SessionDep, _: InternalDep, reason: str = "Resolution SLA breached — auto-escalated"
) -> EscalateResult:
    return await complaint_service.escalate(session, complaint_id, reason=reason)


@router.get(
    "/complaints/{complaint_id}/subscribers", response_model=list[SubscriberInfo], summary="Subscribers (internal)"
)
async def subscribers(complaint_id: str, session: SessionDep, _: InternalDep) -> list[SubscriberInfo]:
    return await complaint_service.list_subscribers(session, complaint_id)


@router.get("/complaints/{complaint_id}", response_model=ComplaintGeoOut, summary="Geo projection (internal)")
async def get_geo(complaint_id: str, session: SessionDep, _: InternalDep) -> ComplaintGeoOut:
    return await complaint_service.get_geo(session, complaint_id)


@router.get("/nearby", response_model=list[ComplaintGeoOut], summary="Bounding-box candidates (internal)")
async def nearby(
    session: SessionDep,
    _: InternalDep,
    org_id: int,
    lat: float,
    lng: float,
    radius_m: float = 500.0,
    type: str | None = None,
    open_only: bool = False,
    since: datetime | None = None,
    exclude_id: str | None = None,
) -> list[ComplaintGeoOut]:
    return await complaint_service.nearby(
        session, org_id=org_id, lat=lat, lng=lng, radius_m=radius_m,
        type=type, open_only=open_only, since=since, exclude_id=exclude_id,
    )


@router.patch(
    "/complaints/{complaint_id}/cluster", response_model=ComplaintGeoOut, summary="Set cluster flag/priority (internal)"
)
async def set_cluster(
    complaint_id: str, payload: ClusterPatchIn, session: SessionDep, _: InternalDep
) -> ComplaintGeoOut:
    return await complaint_service.set_cluster(
        session, complaint_id, cluster_flag=payload.cluster_flag, priority=payload.priority
    )


@router.post(
    "/complaints/{complaint_id}/subscribers", response_model=SubscribeOut, summary="Subscribe to updates (internal)"
)
async def subscribe(
    complaint_id: str, payload: SubscribeIn, session: SessionDep, _: InternalDep
) -> SubscribeOut:
    cid, phone, created = await complaint_service.subscribe(
        session, complaint_id, phone=payload.phone, name=payload.name
    )
    return SubscribeOut(complaint_id=cid, phone=phone, created=created)
