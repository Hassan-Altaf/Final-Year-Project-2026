"""Geo & priority endpoints.

Public:   POST /reverse-geocode, POST /forward-geocode (citizen map utility; gateway gates + rate-limits).
Internal: POST /check-duplicate, POST /detect-cluster (X-Internal-Key; called directly
          by conversation-service and complaint-service, never via the gateway).
Staff:    GET /clusters, PATCH /clusters/{id}/resolve (officer same-org / admin,
          authenticated through the gateway).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from cs_common.errors import NotFoundError
from cs_common.identity import Identity, ensure_org_access

from ..core.deps import SessionDep, require_internal_caller, require_staff
from ..models.base import utcnow
from ..repositories.cluster_repo import ClusterRepository
from ..schemas.geo import (
    ClusterAlertOut,
    ClusterResult,
    DetectClusterRequest,
    DuplicateCheckRequest,
    DuplicateResponse,
    ForwardGeocodeRequest,
    ForwardGeocodeResponse,
    ReverseGeocodeRequest,
    ReverseGeocodeResponse,
)
from ..services import cluster, duplicate, geocoder
from ..config import get_settings

router = APIRouter(tags=["geo"])
settings = get_settings()

InternalDep = Annotated[Identity, Depends(require_internal_caller)]
StaffDep = Annotated[Identity, Depends(require_staff)]


@router.post("/reverse-geocode", response_model=ReverseGeocodeResponse, summary="Reverse geocode coordinates")
async def reverse_geocode(payload: ReverseGeocodeRequest) -> ReverseGeocodeResponse:
    result = await geocoder.reverse_geocode(payload.lat, payload.lng)
    return ReverseGeocodeResponse(**result)


@router.post("/forward-geocode", response_model=ForwardGeocodeResponse, summary="Forward geocode a text address")
async def forward_geocode(payload: ForwardGeocodeRequest) -> ForwardGeocodeResponse:
    result = await geocoder.forward_geocode(payload.query)
    return ForwardGeocodeResponse(**result)


@router.post("/check-duplicate", response_model=DuplicateResponse, summary="Duplicate detection (internal, FR-13)")
async def check_duplicate(payload: DuplicateCheckRequest, _: InternalDep) -> DuplicateResponse:
    result = await duplicate.check_duplicate(
        org_id=payload.org_id, type=payload.type, lat=payload.lat, lng=payload.lng,
        radius_m=settings.geo_duplicate_radius_m,
    )
    return DuplicateResponse(**result)


@router.post("/detect-cluster", response_model=ClusterResult, summary="Cluster detection (internal, FR-22)")
async def detect_cluster(payload: DetectClusterRequest, session: SessionDep, _: InternalDep) -> ClusterResult:
    result = await cluster.detect_for_complaint(session, payload.complaint_id)
    return ClusterResult(**result)


@router.get("/clusters", response_model=list[ClusterAlertOut], summary="Active cluster alerts (officer/admin)")
async def list_clusters(session: SessionDep, identity: StaffDep, org_id: int | None = None) -> list[ClusterAlertOut]:
    repo = ClusterRepository(session)
    if identity.role != "ADMIN":
        org_id = identity.org_id  # officers limited to their organization (FR-21)
    if org_id is None:
        alerts = await repo.list_all_active()
    else:
        ensure_org_access(identity, org_id)
        alerts = await repo.list_active(org_id)
    return [ClusterAlertOut.model_validate(a) for a in alerts]


@router.patch("/clusters/{cluster_id}/resolve", response_model=ClusterAlertOut, summary="Resolve a cluster alert")
async def resolve_cluster(cluster_id: int, session: SessionDep, identity: StaffDep) -> ClusterAlertOut:
    repo = ClusterRepository(session)
    alert = await repo.get(cluster_id)
    if alert is None:
        raise NotFoundError("Cluster alert not found.")
    ensure_org_access(identity, alert.org_id)
    alert.resolved = True
    alert.updated_at = utcnow()
    await session.commit()
    return ClusterAlertOut.model_validate(alert)
