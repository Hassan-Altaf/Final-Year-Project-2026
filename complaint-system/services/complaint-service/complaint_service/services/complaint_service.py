"""Complaint use-cases: create (+PDF +event), detail, track, status transitions.

The complaint record is the source of truth: it is committed BEFORE the
best-effort PDF generation and event publish, so a complaint (incl. a Critical
gas-leak) is never lost if those later steps fail.
"""

from __future__ import annotations

import asyncio
import logging
import secrets
import statistics
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from cs_common import sla
from cs_common.config import find_repo_root
from cs_common.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationAppError,
)
from cs_common.identity import Identity, ensure_org_access

from ..config import SERVICE_DIR, get_settings
from ..events import publisher
from ..models.base import PRIORITIES, utcnow
from ..models.complaint import Complaint
from ..models.feedback import Feedback
from ..models.team_assignment import TeamAssignment
from ..repositories.citizen_repo import CitizenRepository
from ..repositories.complaint_repo import ComplaintRepository
from ..repositories.feedback_repo import FeedbackRepository
from ..repositories.status_repo import StatusRepository
from ..repositories.subscriber_repo import SubscriberRepository
from ..schemas.complaint import (
    AdminOverview,
    AnalyticsOut,
    AnalyticsTrendPoint,
    AssignIn,
    CitizenOut,
    ComplaintCreate,
    ComplaintGeoOut,
    ComplaintMapPoint,
    ComplaintOut,
    ComplaintStats,
    ComplaintSummary,
    CreateResponse,
    EscalateResult,
    FeedbackIn,
    FeedbackOut,
    FieldAnswer,
    FieldTeamOut,
    OrgOverview,
    OverdueComplaint,
    PaginatedComplaints,
    ResolutionByPriority,
    ResolutionStats,
    SatisfactionGroup,
    SatisfactionStats,
    SlaStats,
    SubscriberInfo,
    TrendPoint,
)
from ..schemas.status import StatusHistoryOut
from ..schemas.status import BulkStatusResult
from ..schemas.track import TimelineItem, TrackResponse
from . import clients, id_generator, lifecycle
from .pdf_generator import build_pdf

logger = logging.getLogger("cs.complaint")
settings = get_settings()

# Photo evidence lives in the shared repo data dir (written by conversation-service).
_PHOTOS_DIR = (find_repo_root(SERVICE_DIR) / "data" / "photos").resolve()
_PHOTO_MEDIA = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}

SAFETY_TEXT = (
    "Gas leak emergency: evacuate immediately, do not switch anything on or off, open windows, "
    "and call the emergency helpline now. Your complaint has been logged as CRITICAL for urgent response."
)


def _pdf_url(complaint_id: str, token: str | None) -> str:
    """Tokenised PDF link — the token gates the PII-bearing official PDF (privacy fix)."""
    base = f"/api/complaints/{complaint_id}/pdf"
    return f"{base}?token={token}" if token else base


async def _generate_pdf_with_retry(complaint: Complaint, org_name: str, citizen, attempts: int = 3) -> Path | None:
    path = settings.pdf_dir / f"{complaint.complaint_id}.pdf"
    for attempt in range(1, attempts + 1):
        try:
            await run_in_threadpool(build_pdf, path, org_name=org_name, complaint=complaint, citizen=citizen)
            return path
        except Exception as exc:  # noqa: BLE001
            logger.warning("pdf_attempt_failed id=%s attempt=%s error=%s", complaint.complaint_id, attempt, exc)
            await asyncio.sleep(0.4 * attempt)
    logger.error("pdf_generation_failed id=%s", complaint.complaint_id)
    return None


async def create_complaint(session: AsyncSession, data: ComplaintCreate) -> CreateResponse:
    org = await clients.get_organization(data.org_id)
    if org is None:
        raise NotFoundError("Organization not found.")

    # Final priority = KB base + field signals (FR-22); emergency is always Critical (FR-17).
    field_dicts = [f.model_dump() for f in data.fields]
    base = data.priority if data.priority in PRIORITIES else "Medium"
    priority = sla.final_priority(base, fields=field_dicts)
    if data.emergency:
        priority = "Critical"
    created_at = utcnow()
    response_due_at, resolution_due_at = sla.sla_deadlines(priority, created_at)
    access_token = secrets.token_urlsafe(24)

    citizen = await CitizenRepository(session).upsert_by_phone(
        name=data.citizen.name, phone=data.citizen.phone, email=data.citizen.email
    )
    complaint_id = await id_generator.generate_complaint_id(session, data.org_id, org["short_name"])

    complaint = Complaint(
        complaint_id=complaint_id,
        citizen_id=citizen.citizen_id,
        org_id=data.org_id,
        type=data.type,
        type_label=data.type_label,
        description=data.description,
        language=data.language if data.language in ("en", "ur") else "en",
        status="Submitted",
        priority=priority,
        emergency=data.emergency,
        latitude=data.latitude,
        longitude=data.longitude,
        location_method=data.location_method,
        location_address=data.location_address,
        photo_path=data.photo_path,
        photo_verified=data.photo_verified,
        fields=field_dicts,
        created_at=created_at,
        response_due_at=response_due_at,
        resolution_due_at=resolution_due_at,
        access_token=access_token,
    )
    await ComplaintRepository(session).add(complaint)
    StatusRepository(session).add(
        complaint_id=complaint_id, from_status=None, to_status="Submitted",
        note="Complaint submitted via chatbot", changed_by="citizen",
    )
    await session.commit()  # <-- source of truth persisted before PDF/event

    pdf_path = await _generate_pdf_with_retry(complaint, org["name"], citizen)
    if pdf_path is not None:
        complaint.pdf_path = str(pdf_path)
        await session.commit()

    await publisher.publish_complaint_created(complaint)
    # Best-effort cluster detection (direct call; works even with Redis down).
    if complaint.latitude is not None and complaint.longitude is not None:
        await clients.request_cluster_detection(complaint_id)

    return CreateResponse(
        complaint_id=complaint_id,
        status=complaint.status,
        priority=priority,
        pdf_url=_pdf_url(complaint_id, access_token),
        safety_instructions=SAFETY_TEXT if data.emergency else None,
        response_due_at=response_due_at,
        resolution_due_at=resolution_due_at,
    )


async def get_detail(session: AsyncSession, complaint_id: str) -> ComplaintOut:
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    history = await StatusRepository(session).list_for(complaint_id)
    fb = await FeedbackRepository(session).get_for_complaint(complaint_id)
    return ComplaintOut(
        complaint_id=complaint.complaint_id,
        org_id=complaint.org_id,
        type=complaint.type,
        type_label=complaint.type_label,
        description=complaint.description,
        status=complaint.status,
        priority=complaint.priority,
        emergency=complaint.emergency,
        location_address=complaint.location_address,
        latitude=float(complaint.latitude) if complaint.latitude is not None else None,
        longitude=float(complaint.longitude) if complaint.longitude is not None else None,
        location_method=complaint.location_method,
        language=complaint.language,
        photo_path=complaint.photo_path,
        photo_verified=complaint.photo_verified,
        cluster_flag=complaint.cluster_flag,
        assigned_team_id=complaint.assigned_team_id,
        assigned_team_name=complaint.assigned_team_name,
        pdf_url=_pdf_url(complaint.complaint_id, complaint.access_token),
        fields=[FieldAnswer(**f) for f in (complaint.fields or [])],
        citizen=CitizenOut.model_validate(complaint.citizen),
        created_at=complaint.created_at,
        updated_at=complaint.updated_at,
        response_due_at=complaint.response_due_at,
        resolution_due_at=complaint.resolution_due_at,
        resolved_at=complaint.resolved_at,
        feedback=_feedback_out(fb),
        status_history=[StatusHistoryOut.model_validate(h) for h in history],
    )


def _feedback_out(fb: Feedback | None) -> FeedbackOut | None:
    if fb is None:
        return None
    return FeedbackOut(rating=fb.rating, comments=fb.comments, submitted_at=fb.created_at)


async def track(session: AsyncSession, complaint_id: str) -> TrackResponse:
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("No complaint found with that ID. Please check and try again.")
    history = await StatusRepository(session).list_for(complaint_id)
    fb = await FeedbackRepository(session).get_for_complaint(complaint_id)
    timeline = [TimelineItem(status=h.to_status, note=h.note, at=h.created_at) for h in history]
    return TrackResponse(
        complaint_id=complaint.complaint_id,
        status=complaint.status,
        priority=complaint.priority,
        created_at=complaint.created_at,
        timeline=timeline,
        pdf_url=_pdf_url(complaint.complaint_id, complaint.access_token),
        feedback_submitted=fb is not None,
    )


async def update_status(
    session: AsyncSession, complaint_id: str, to_status: str, note: str | None, actor: Identity
) -> Complaint:
    repo = ComplaintRepository(session)
    complaint = await repo.get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    ensure_org_access(actor, complaint.org_id)  # officers limited to their org (FR-21)
    from_status = complaint.status
    lifecycle.assert_transition(from_status, to_status)
    complaint.status = to_status
    # Stamp the resolution time once (drives resolution-time + SLA-met analytics).
    if to_status == "Resolved" and complaint.resolved_at is None:
        complaint.resolved_at = utcnow()
    StatusRepository(session).add(
        complaint_id=complaint_id, from_status=from_status, to_status=to_status,
        note=note, changed_by=f"{actor.role}#{actor.user_id}" if actor.user_id else (actor.role or "system"),
    )
    await session.commit()
    await publisher.publish_status_changed(complaint, from_status, to_status)
    return complaint


async def bulk_update_status(
    session: AsyncSession, complaint_ids: list[str], to_status: str, note: str | None, actor: Identity
) -> BulkStatusResult:
    updated, failed = 0, []
    for cid in complaint_ids:
        try:
            await update_status(session, cid, to_status, note, actor)
            updated += 1
        except Exception:  # noqa: BLE001
            failed.append(cid)
    return BulkStatusResult(updated=updated, failed=failed)


async def export_csv(
    session: AsyncSession, *, org_id: int | None, status: str | None = None, priority: str | None = None,
    type: str | None = None, q: str | None = None, date_from: datetime | None = None,
    date_to: datetime | None = None, escalated: bool | None = None, cluster_flag: bool | None = None,
) -> str:
    import csv
    import io

    rows, _ = await ComplaintRepository(session).filtered(
        org_id=org_id, status=status, priority=priority, type=type, q=q,
        date_from=date_from, date_to=date_to, escalated=escalated, cluster_flag=cluster_flag,
        page=1, page_size=5000,
    )
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["complaint_id", "type", "status", "priority", "team", "created_at", "resolution_due_at"])
    for r in rows:
        w.writerow([r.complaint_id, r.type_label or r.type, r.status, r.priority, r.assigned_team_name or "", r.created_at, r.resolution_due_at or ""])
    return buf.getvalue()


_FEEDBACK_ALLOWED = ("Resolved", "Closed")


async def submit_feedback(session: AsyncSession, complaint_id: str, data: FeedbackIn) -> FeedbackOut:
    """Citizen resolution feedback (FR-27): only after resolution, and only once."""
    repo = ComplaintRepository(session)
    complaint = await repo.get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if complaint.status not in _FEEDBACK_ALLOWED:
        raise ConflictError("Feedback can be left only after the complaint is resolved.")
    feedback_repo = FeedbackRepository(session)
    if await feedback_repo.get_for_complaint(complaint_id) is not None:
        raise ConflictError("Feedback has already been submitted for this complaint.")
    comments = (data.comments or "").strip() or None
    fb = await feedback_repo.add(
        Feedback(complaint_id=complaint_id, rating=data.rating, comments=comments, created_at=utcnow())
    )
    await session.commit()
    return FeedbackOut(rating=fb.rating, comments=fb.comments, submitted_at=fb.created_at)


async def list_complaints(
    session: AsyncSession,
    *,
    org_id: int | None,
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
    rows, total = await ComplaintRepository(session).filtered(
        org_id=org_id, status=status, priority=priority, type=type, q=q,
        date_from=date_from, date_to=date_to, escalated=escalated, cluster_flag=cluster_flag,
        team_id=team_id, sort_by=sort_by, order=order, page=page, page_size=page_size,
    )
    return PaginatedComplaints(
        items=[ComplaintSummary.model_validate(r) for r in rows],
        total=total, page=page, page_size=page_size,
    )


async def map_points(session: AsyncSession, *, org_id: int | None) -> list[ComplaintMapPoint]:
    rows = await ComplaintRepository(session).map_points(org_id)
    return [
        ComplaintMapPoint(
            complaint_id=r.complaint_id, latitude=float(r.latitude), longitude=float(r.longitude),
            priority=r.priority, status=r.status, type_label=r.type_label, cluster_flag=r.cluster_flag,
            emergency=r.emergency,
        )
        for r in rows
    ]


async def stats(session: AsyncSession, *, org_id: int | None) -> ComplaintStats:
    data = await ComplaintRepository(session).stats(org_id, utcnow())
    trend = [TrendPoint(date=d, count=c) for d, c in sorted(data["trend"].items())]
    return ComplaintStats(**{**data, "trend": trend})


def _avg(values: list[float]) -> float:
    return round(statistics.mean(values), 2) if values else 0.0


def _grouped_satisfaction(pairs: list[tuple[str, int]]) -> list[SatisfactionGroup]:
    """pairs = [(label, rating)] -> per-label average + count."""
    buckets: dict[str, list[int]] = {}
    for label, rating in pairs:
        buckets.setdefault(label, []).append(rating)
    groups = [SatisfactionGroup(label=k, average=_avg([float(r) for r in v]), count=len(v)) for k, v in buckets.items()]
    return sorted(groups, key=lambda g: g.count, reverse=True)


async def analytics(
    session: AsyncSession, *, org_id: int | None,
    date_from: datetime | None = None, date_to: datetime | None = None,
    priority: str | None = None, type: str | None = None, team: str | None = None,
) -> AnalyticsOut:
    """Satisfaction (FR-27), resolution-time, SLA performance and trends."""
    repo = ComplaintRepository(session)
    now = utcnow()
    since = date_from or (now - timedelta(days=13))
    fb = await repo.analytics_feedback(org_id, date_from=date_from, date_to=date_to, priority=priority, type=type, team=team)
    resolved = await repo.analytics_resolved(org_id, date_from=date_from, date_to=date_to, priority=priority, type=type, team=team)
    volume = await repo.analytics_volume(org_id, since, date_to=date_to, priority=priority, type=type, team=team)

    # --- Satisfaction ---
    ratings = [int(r) for r, _t, _o, _at in fb]
    distribution = {str(i): sum(1 for r in ratings if r == i) for i in range(1, 6)}
    by_team = _grouped_satisfaction([((t or "Unassigned"), int(r)) for r, t, _o, _at in fb])
    by_org: list[SatisfactionGroup] = []
    if org_id is None and fb:
        labels = {o["id"]: o["short_name"] for o in await clients.list_organizations()}
        by_org = _grouped_satisfaction([(labels.get(o, f"Org {o}"), int(r)) for r, _t, o, _at in fb])
    satisfaction = SatisfactionStats(
        average=_avg([float(r) for r in ratings]), count=len(ratings),
        distribution=distribution, by_team=by_team, by_org=by_org,
    )

    # --- Resolution time (hours) ---
    durations: list[float] = []
    by_priority_h: dict[str, list[float]] = {}
    for priority, created, resolved_at, _due in resolved:
        if created and resolved_at:
            hours = (resolved_at - created).total_seconds() / 3600
            durations.append(hours)
            by_priority_h.setdefault(priority, []).append(hours)
    resolution = ResolutionStats(
        avg_hours=_avg(durations),
        median_hours=round(statistics.median(durations), 2) if durations else 0.0,
        count=len(durations),
        by_priority=[
            ResolutionByPriority(priority=p, avg_hours=_avg(v), count=len(v))
            for p, v in sorted(by_priority_h.items())
        ],
    )

    # --- SLA performance (among resolved with a deadline) ---
    judged = [(r, d) for _p, _c, r, d in resolved if r and d]
    met = sum(1 for r, d in judged if r <= d)
    sla = SlaStats(
        resolved=len(judged), met=met, breached=len(judged) - met,
        met_rate=round(met / len(judged), 3) if judged else 0.0,
    )

    # --- Trend (last 14 days: daily volume + average rating) ---
    ratings_by_day: dict[str, list[int]] = {}
    for r, _t, _o, at in fb:
        ratings_by_day.setdefault(str(at.date()), []).append(int(r))
    trend: list[AnalyticsTrendPoint] = []
    for offset in range(13, -1, -1):
        day = str((now - timedelta(days=offset)).date())
        day_ratings = ratings_by_day.get(day, [])
        trend.append(AnalyticsTrendPoint(
            date=day, volume=volume.get(day, 0),
            avg_rating=_avg([float(r) for r in day_ratings]) if day_ratings else None,
        ))

    return AnalyticsOut(satisfaction=satisfaction, resolution=resolution, sla=sla, trend=trend)


async def admin_overview(session: AsyncSession) -> AdminOverview:
    """Cross-organization overview for the admin dashboard: per-org complaint metrics
    (+ KB doc counts) and system-wide totals."""
    metrics = await ComplaintRepository(session).overview(utcnow())
    orgs = await clients.list_organizations()
    kb_counts = await clients.get_kb_counts()

    org_views: list[OrgOverview] = []
    for org in orgs:
        m = metrics.get(org["id"], {})
        org_views.append(OrgOverview(
            org_id=org["id"], name=org["name"], short_name=org["short_name"], domain=org.get("domain"),
            total=m.get("total", 0), total_open=m.get("total_open", 0),
            escalated=m.get("escalated", 0), sla_breached=m.get("sla_breached", 0),
            kb_documents=kb_counts.get(org["id"], 0),
            by_status=m.get("by_status", {}), by_priority=m.get("by_priority", {}),
        ))
    org_views.sort(key=lambda o: o.total, reverse=True)

    return AdminOverview(
        organizations=org_views,
        total_complaints=sum(o.total for o in org_views),
        total_open=sum(o.total_open for o in org_views),
        total_escalated=sum(o.escalated for o in org_views),
        total_sla_breached=sum(o.sla_breached for o in org_views),
        total_kb_documents=sum(o.kb_documents for o in org_views),
        organization_count=len(org_views),
    )


async def field_teams(session: AsyncSession, *, org_id: int) -> list[FieldTeamOut]:
    teams = await clients.get_field_teams(org_id)
    return [FieldTeamOut(id=t["id"], name=t["name"], email=t.get("email")) for t in teams]


async def assign_team(session: AsyncSession, complaint_id: str, payload: AssignIn, actor: Identity) -> ComplaintOut:
    repo = ComplaintRepository(session)
    complaint = await repo.get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    ensure_org_access(actor, complaint.org_id)  # officers limited to their org (FR-21)

    teams = await clients.get_field_teams(complaint.org_id)
    team = next((t for t in teams if t["id"] == payload.team_id), None)
    if team is None:
        raise ValidationAppError("That field team does not belong to this organization.")

    actor_label = f"{actor.role}#{actor.user_id}" if actor.user_id else (actor.role or "officer")
    complaint.assigned_team_id = payload.team_id
    complaint.assigned_team_name = team["name"]
    session.add(TeamAssignment(
        complaint_id=complaint_id, team_id=payload.team_id, team_name=team["name"], assigned_by=actor_label,
    ))

    from_status = complaint.status
    note = f"Assigned to field team: {team['name']}"
    if from_status != "Assigned" and "Assigned" in lifecycle.ALLOWED_TRANSITIONS.get(from_status, set()):
        complaint.status = "Assigned"
        StatusRepository(session).add(
            complaint_id=complaint_id, from_status=from_status, to_status="Assigned",
            note=note, changed_by=actor_label,
        )
    await session.commit()
    if complaint.status != from_status:
        await publisher.publish_status_changed(complaint, from_status, complaint.status)
    return await get_detail(session, complaint_id)


async def get_geo(session: AsyncSession, complaint_id: str) -> ComplaintGeoOut:
    """Compact geo/priority projection of one complaint (internal, for geo-priority)."""
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    return ComplaintGeoOut.model_validate(complaint)


async def nearby(
    session: AsyncSession,
    *,
    org_id: int,
    lat: float,
    lng: float,
    radius_m: float,
    type: str | None = None,
    open_only: bool = False,
    since: datetime | None = None,
    exclude_id: str | None = None,
) -> list[ComplaintGeoOut]:
    """Bounding-box candidates for geo-priority's duplicate/cluster refinement."""
    rows = await ComplaintRepository(session).nearby(
        org_id=org_id, lat=lat, lng=lng, radius_m=radius_m,
        type=type, open_only=open_only, since=since, exclude_id=exclude_id,
    )
    return [ComplaintGeoOut.model_validate(r) for r in rows]


async def set_cluster(
    session: AsyncSession, complaint_id: str, *, cluster_flag: bool, priority: str | None
) -> ComplaintGeoOut:
    """Internal: flag a complaint as a cluster member and (optionally) raise its
    priority, recomputing the SLA deadlines from the new priority."""
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    complaint.cluster_flag = cluster_flag
    if priority is not None:
        complaint.priority = sla.normalize_priority(priority)
        base_time = complaint.created_at or utcnow()
        complaint.response_due_at, complaint.resolution_due_at = sla.sla_deadlines(
            complaint.priority, base_time
        )
    await session.commit()
    return ComplaintGeoOut.model_validate(complaint)


_ESCALATABLE = ("Submitted", "Assigned", "In Progress")


async def escalate(session: AsyncSession, complaint_id: str, *, reason: str) -> EscalateResult:
    """Auto-escalate an overdue complaint to 'Escalated'. Idempotent: a no-op if the
    complaint is already escalated / resolved / closed (so it never escalates twice)."""
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    if complaint.status not in _ESCALATABLE:
        return EscalateResult(complaint_id=complaint_id, escalated=False, status=complaint.status)

    from_status = complaint.status
    complaint.status = "Escalated"
    StatusRepository(session).add(
        complaint_id=complaint_id, from_status=from_status, to_status="Escalated",
        note=reason, changed_by="system",
    )
    await session.commit()
    await publisher.publish_complaint_escalated(complaint, reason=reason)
    return EscalateResult(complaint_id=complaint_id, escalated=True, status="Escalated")


async def list_overdue(session: AsyncSession) -> list[OverdueComplaint]:
    """Open complaints past their resolution SLA (for the escalation scheduler)."""
    rows = await ComplaintRepository(session).list_overdue(utcnow())
    return [
        OverdueComplaint(
            complaint_id=r.complaint_id, org_id=r.org_id, priority=r.priority, language=r.language,
            status=r.status, type_label=r.type_label, resolution_due_at=r.resolution_due_at,
            citizen=CitizenOut.model_validate(r.citizen),
        )
        for r in rows
    ]


async def list_subscribers(session: AsyncSession, complaint_id: str) -> list[SubscriberInfo]:
    rows = await SubscriberRepository(session).list_for(complaint_id)
    return [SubscriberInfo.model_validate(r) for r in rows]


async def subscribe(
    session: AsyncSession, complaint_id: str, *, phone: str, name: str | None
) -> tuple[str, str, bool]:
    """Subscribe a citizen (by phone) to an existing complaint's updates (no new record)."""
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    _sub, created = await SubscriberRepository(session).subscribe(
        complaint_id=complaint_id, phone=phone, name=name
    )
    await session.commit()
    return complaint_id, phone, created


async def get_photo_path(session: AsyncSession, complaint_id: str, actor: Identity) -> tuple[Path, str]:
    """Resolve a complaint's stored photo for serving (FR-12). Officers are limited to
    their own org. Raises NotFoundError if there is no photo or the file is missing."""
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    ensure_org_access(actor, complaint.org_id)  # officer same-org / admin (FR-21)
    if not complaint.photo_path:
        raise NotFoundError("No photo is attached to this complaint.")
    path = (find_repo_root(SERVICE_DIR) / complaint.photo_path).resolve()
    # Containment check — never serve anything outside the photos directory.
    if not path.is_relative_to(_PHOTOS_DIR) or not path.exists():
        raise NotFoundError("The photo file could not be found.")
    return path, _PHOTO_MEDIA.get(path.suffix.lower(), "application/octet-stream")


def _authorize_pdf(complaint: Complaint, token: str | None, actor: Identity | None) -> None:
    """The PII-bearing PDF requires a valid per-complaint token OR an officer-same-org/admin
    (privacy fix — it is no longer reachable by a guessed complaint id alone)."""
    if token and complaint.access_token and secrets.compare_digest(token, complaint.access_token):
        return
    if actor is not None and actor.role in ("ADMIN", "AUTHORITY_OFFICER", "FIELD_TEAM"):
        ensure_org_access(actor, complaint.org_id)  # officers limited to their org
        return
    raise ForbiddenError("A valid access token is required to download this PDF.")


async def get_or_generate_pdf(
    session: AsyncSession, complaint_id: str, *, token: str | None = None, actor: Identity | None = None
) -> Path:
    complaint = await ComplaintRepository(session).get(complaint_id)
    if complaint is None:
        raise NotFoundError("Complaint not found.")
    _authorize_pdf(complaint, token, actor)
    if complaint.pdf_path:
        existing = Path(complaint.pdf_path)
        if existing.exists():
            return existing
    org = await clients.get_organization(complaint.org_id)
    org_name = org["name"] if org else f"Organization {complaint.org_id}"
    path = await _generate_pdf_with_retry(complaint, org_name, complaint.citizen)
    if path is None:
        raise ServiceUnavailableError("Could not generate the complaint PDF right now.")
    complaint.pdf_path = str(path)
    await session.commit()
    return path
