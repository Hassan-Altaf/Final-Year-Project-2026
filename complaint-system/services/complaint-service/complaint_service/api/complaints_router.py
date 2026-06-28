"""Complaint endpoints.

Path scheme matches the gateway, which strips the full `/api/complaints` prefix
(e.g. GET /api/complaints/{id}/track -> this service's GET /{id}/track). Collection
endpoints use explicit sub-paths (/list, /map, /stats, /field-teams) — reached as
/api/complaints/list etc. — and are declared before GET /{id} so they aren't
shadowed by the id route. `create` (POST /complaints) is an internal direct call.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, StreamingResponse

from cs_common.errors import ForbiddenError, ValidationAppError
from cs_common.identity import Identity, ensure_org_access, identity_from_headers, require_roles

from ..core.deps import SessionDep, require_internal_caller, require_staff
from ..schemas.complaint import (
    AdminOverview,
    AnalyticsOut,
    AssignIn,
    ComplaintCreate,
    ComplaintMapPoint,
    ComplaintOut,
    ComplaintStats,
    CreateResponse,
    FeedbackIn,
    FeedbackOut,
    FieldTeamOut,
    PaginatedComplaints,
)
from ..schemas.status import BulkStatusResult, BulkStatusUpdate, StatusUpdate
from ..schemas.track import TrackResponse
from ..services import complaint_service

router = APIRouter(tags=["complaints"])

InternalDep = Annotated[Identity, Depends(require_internal_caller)]
StaffDep = Annotated[Identity, Depends(require_staff)]
AdminDep = Annotated[Identity, Depends(require_roles("ADMIN"))]


@router.get("/admin/overview", response_model=AdminOverview, summary="Cross-org overview (admin only)")
async def admin_overview(session: SessionDep, _: AdminDep) -> AdminOverview:
    return await complaint_service.admin_overview(session)


@router.get("/analytics", response_model=AnalyticsOut, summary="Satisfaction + performance analytics (FR-27)")
async def analytics(
    session: SessionDep, identity: StaffDep, org_id: int | None = None,
    date_from: datetime | None = None, date_to: datetime | None = None,
    priority: str | None = None, type: str | None = None, team: str | None = None,
) -> AnalyticsOut:
    return await complaint_service.analytics(
        session, org_id=_scope_org(identity, org_id),
        date_from=date_from, date_to=date_to, priority=priority, type=type, team=team,
    )


@router.get("/export", summary="Export complaints as CSV")
async def export_csv(
    session: SessionDep, identity: StaffDep, org_id: int | None = None,
    status: str | None = None, priority: str | None = None, type: str | None = None,
    q: str | None = None, date_from: datetime | None = None, date_to: datetime | None = None,
    escalated: bool | None = None, cluster_flag: bool | None = None,
) -> StreamingResponse:
    csv_data = await complaint_service.export_csv(
        session, org_id=_scope_org(identity, org_id), status=status, priority=priority, type=type, q=q,
        date_from=date_from, date_to=date_to, escalated=escalated, cluster_flag=cluster_flag,
    )
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="complaints.csv"'},
    )


@router.post("/bulk-status", response_model=BulkStatusResult, summary="Bulk status update")
async def bulk_status(payload: BulkStatusUpdate, session: SessionDep, identity: StaffDep) -> BulkStatusResult:
    return await complaint_service.bulk_update_status(
        session, payload.complaint_ids, payload.to_status, payload.note, identity,
    )


def _scope_org(identity: Identity, org_id: int | None) -> int | None:
    """Officers are auto-scoped to their org; admins may pass any org_id."""
    return org_id if identity.role == "ADMIN" else identity.org_id


@router.post("/complaints", response_model=CreateResponse, status_code=201, summary="Create a complaint (internal)")
async def create_complaint(payload: ComplaintCreate, session: SessionDep, _: InternalDep) -> CreateResponse:
    return await complaint_service.create_complaint(session, payload)


@router.get("/list", response_model=PaginatedComplaints, summary="Inbox: filter/sort/paginate (officer own-org)")
async def list_complaints(
    session: SessionDep,
    identity: StaffDep,
    org_id: int | None = None,
    status: str | None = None,
    priority: str | None = None,
    type: str | None = None,
    q: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    escalated: bool | None = None,
    cluster_flag: bool | None = None,
    team_id: int | None = None,
    sort_by: str = "created_at",
    order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> PaginatedComplaints:
    return await complaint_service.list_complaints(
        session, org_id=_scope_org(identity, org_id), status=status, priority=priority, type=type, q=q,
        date_from=date_from, date_to=date_to, escalated=escalated, cluster_flag=cluster_flag,
        team_id=team_id, sort_by=sort_by, order=order, page=max(page, 1), page_size=min(max(page_size, 1), 100),
    )


@router.get("/map", response_model=list[ComplaintMapPoint], summary="Map markers (officer own-org)")
async def map_points(session: SessionDep, identity: StaffDep, org_id: int | None = None) -> list[ComplaintMapPoint]:
    return await complaint_service.map_points(session, org_id=_scope_org(identity, org_id))


@router.get("/stats", response_model=ComplaintStats, summary="Dashboard KPIs (officer own-org)")
async def stats(session: SessionDep, identity: StaffDep, org_id: int | None = None) -> ComplaintStats:
    return await complaint_service.stats(session, org_id=_scope_org(identity, org_id))


@router.get("/field-teams", response_model=list[FieldTeamOut], summary="Field teams for assignment (officer own-org)")
async def field_teams(session: SessionDep, identity: StaffDep, org_id: int | None = None) -> list[FieldTeamOut]:
    scoped = _scope_org(identity, org_id)
    if scoped is None:
        raise ValidationAppError("org_id is required.")
    return await complaint_service.field_teams(session, org_id=scoped)


@router.get("/{complaint_id}/track", response_model=TrackResponse, summary="Public status timeline (FR-19)")
async def track(complaint_id: str, session: SessionDep) -> TrackResponse:
    return await complaint_service.track(session, complaint_id)


@router.get("/{complaint_id}/pdf", summary="Download the official PDF (token or officer/admin)")
async def download_pdf(
    complaint_id: str, session: SessionDep, request: Request, token: str | None = None
) -> FileResponse:
    # The PDF carries citizen PII — require the per-complaint token OR a staff identity.
    identity = identity_from_headers(request)
    actor = identity if identity.role else None
    if token is None and actor is None:
        raise ForbiddenError("A valid access token is required to download this PDF.")
    path = await complaint_service.get_or_generate_pdf(session, complaint_id, token=token, actor=actor)
    return FileResponse(path, media_type="application/pdf", filename=f"{complaint_id}.pdf")


@router.post("/{complaint_id}/feedback", response_model=FeedbackOut, summary="Submit resolution feedback (FR-27)")
async def submit_feedback(complaint_id: str, payload: FeedbackIn, session: SessionDep) -> FeedbackOut:
    # Public (the citizen submits from the public Track page); only after resolution + once.
    return await complaint_service.submit_feedback(session, complaint_id, payload)


@router.get("/{complaint_id}/photo", summary="Photo evidence (officer same-org / admin, FR-12)")
async def download_photo(complaint_id: str, session: SessionDep, identity: StaffDep) -> FileResponse:
    path, media_type = await complaint_service.get_photo_path(session, complaint_id, identity)
    return FileResponse(path, media_type=media_type)


@router.patch("/{complaint_id}/status", response_model=ComplaintOut, summary="Transition status")
async def update_status(
    complaint_id: str, payload: StatusUpdate, session: SessionDep, identity: StaffDep
) -> ComplaintOut:
    await complaint_service.update_status(session, complaint_id, payload.to_status, payload.note, identity)
    return await complaint_service.get_detail(session, complaint_id)


@router.post("/{complaint_id}/assign", response_model=ComplaintOut, summary="Assign a field team (FR-24)")
async def assign_team(
    complaint_id: str, payload: AssignIn, session: SessionDep, identity: StaffDep
) -> ComplaintOut:
    return await complaint_service.assign_team(session, complaint_id, payload, identity)


@router.get("/{complaint_id}", response_model=ComplaintOut, summary="Full detail (officer same-org / admin)")
async def get_complaint(complaint_id: str, session: SessionDep, identity: StaffDep) -> ComplaintOut:
    detail = await complaint_service.get_detail(session, complaint_id)
    ensure_org_access(identity, detail.org_id)
    return detail
