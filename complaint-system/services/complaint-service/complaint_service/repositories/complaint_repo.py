from __future__ import annotations

import math
from datetime import datetime, timedelta

from sqlalchemy import String, case, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from ..models.complaint import Complaint
from ..models.feedback import Feedback

# Open = not yet finished (used by duplicate detection + dashboard stats).
_CLOSED_STATUSES = ("Resolved", "Closed")

# Severity rank for "sort by priority".
_PRIORITY_RANK = case(
    (Complaint.priority == "Critical", 3),
    (Complaint.priority == "High", 2),
    (Complaint.priority == "Medium", 1),
    else_=0,
)
_SORTABLE = {
    "created_at": Complaint.created_at,
    "resolution_due_at": Complaint.resolution_due_at,
    "priority": _PRIORITY_RANK,
    "status": Complaint.status,
}


def bounding_box(lat: float, lng: float, radius_m: float) -> tuple[float, float, float, float]:
    """Coarse lat/lng box around a point (cheap SQL prefilter; geo-priority refines
    with precise haversine). Returns (min_lat, max_lat, min_lng, max_lng)."""
    dlat = radius_m / 111_320.0
    dlng = radius_m / (111_320.0 * max(math.cos(math.radians(lat)), 0.01))
    return lat - dlat, lat + dlat, lng - dlng, lng + dlng


class ComplaintRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, complaint: Complaint) -> Complaint:
        self.session.add(complaint)
        await self.session.flush()
        return complaint

    async def get(self, complaint_id: str) -> Complaint | None:
        stmt = (
            select(Complaint)
            .options(joinedload(Complaint.citizen))
            .where(Complaint.complaint_id == complaint_id)
        )
        return (await self.session.execute(stmt)).unique().scalar_one_or_none()

    async def list(self, *, org_id: int | None = None, status: str | None = None) -> list[Complaint]:
        stmt = select(Complaint).order_by(Complaint.created_at.desc())
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        if status is not None:
            stmt = stmt.where(Complaint.status == status)
        return list((await self.session.execute(stmt)).scalars().all())

    def _filter(self, stmt, *, org_id, status, priority, type, q, date_from, date_to, escalated, cluster_flag, team_id=None):
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        if status:
            stmt = stmt.where(Complaint.status == status)
        if priority:
            stmt = stmt.where(Complaint.priority == priority)
        if type:
            stmt = stmt.where(Complaint.type == type)
        if team_id is not None:
            stmt = stmt.where(Complaint.assigned_team_id == team_id)
        if escalated is True:
            stmt = stmt.where(Complaint.status == "Escalated")
        if cluster_flag is True:
            stmt = stmt.where(Complaint.cluster_flag.is_(True))
        if date_from is not None:
            stmt = stmt.where(Complaint.created_at >= date_from)
        if date_to is not None:
            stmt = stmt.where(Complaint.created_at <= date_to)
        if q:
            like = f"%{q.lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(cast(Complaint.complaint_id, String)).like(like),
                    func.lower(Complaint.description).like(like),
                    func.lower(func.coalesce(Complaint.type_label, "")).like(like),
                )
            )
        return stmt

    async def filtered(
        self, *, org_id: int | None, status: str | None = None, priority: str | None = None,
        type: str | None = None, q: str | None = None, date_from: datetime | None = None,
        date_to: datetime | None = None, escalated: bool | None = None, cluster_flag: bool | None = None,
        team_id: int | None = None,
        sort_by: str = "created_at", order: str = "desc", page: int = 1, page_size: int = 20,
    ) -> tuple[list[Complaint], int]:
        kwargs = dict(org_id=org_id, status=status, priority=priority, type=type, q=q,
                      date_from=date_from, date_to=date_to, escalated=escalated, cluster_flag=cluster_flag, team_id=team_id)
        total = await self.session.scalar(self._filter(select(func.count(Complaint.complaint_id)), **kwargs))

        col = _SORTABLE.get(sort_by, Complaint.created_at)
        ordering = col.desc() if order == "desc" else col.asc()
        stmt = self._filter(select(Complaint), **kwargs).order_by(ordering, Complaint.complaint_id.desc())
        stmt = stmt.limit(page_size).offset(max(page - 1, 0) * page_size)
        rows = list((await self.session.execute(stmt)).scalars().all())
        return rows, int(total or 0)

    async def map_points(self, org_id: int | None) -> list[Complaint]:
        stmt = select(Complaint).where(Complaint.latitude.is_not(None), Complaint.longitude.is_not(None))
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        return list((await self.session.execute(stmt)).scalars().all())

    async def _count(self, *conds, org_id: int | None) -> int:
        stmt = select(func.count(Complaint.complaint_id))
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        for cond in conds:
            stmt = stmt.where(cond)
        return int(await self.session.scalar(stmt) or 0)

    async def _group_count(self, column, org_id: int | None) -> dict[str, int]:
        stmt = select(column, func.count(Complaint.complaint_id))
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        stmt = stmt.group_by(column)
        return {str(k): int(v) for k, v in (await self.session.execute(stmt)).all()}

    async def stats(self, org_id: int | None, now: datetime, *, at_risk_hours: int = 6, trend_days: int = 7) -> dict:
        by_status = await self._group_count(Complaint.status, org_id)
        by_priority = await self._group_count(Complaint.priority, org_id)
        total = sum(by_status.values())
        open_count = total - by_status.get("Resolved", 0) - by_status.get("Closed", 0)
        escalated = by_status.get("Escalated", 0)
        breached = await self._count(
            Complaint.resolution_due_at.is_not(None), Complaint.resolution_due_at < now,
            Complaint.status.not_in(_CLOSED_STATUSES + ("Escalated",)), org_id=org_id,
        )
        at_risk = await self._count(
            Complaint.resolution_due_at.is_not(None), Complaint.resolution_due_at >= now,
            Complaint.resolution_due_at < now + timedelta(hours=at_risk_hours),
            Complaint.status.not_in(_CLOSED_STATUSES), org_id=org_id,
        )
        # Created-per-day trend over the window.
        day = func.date(Complaint.created_at)
        tstmt = select(day, func.count(Complaint.complaint_id)).where(
            Complaint.created_at >= now - timedelta(days=trend_days)
        )
        if org_id is not None:
            tstmt = tstmt.where(Complaint.org_id == org_id)
        tstmt = tstmt.group_by(day).order_by(day)
        trend = {str(d): int(c) for d, c in (await self.session.execute(tstmt)).all()}
        return {
            "total": total, "total_open": open_count, "by_status": by_status, "by_priority": by_priority,
            "escalated": escalated, "sla_breached": breached, "sla_at_risk": at_risk, "trend": trend,
        }

    async def overview(self, now: datetime) -> dict[int, dict]:
        """Per-organization complaint metrics for the admin cross-org overview."""
        result: dict[int, dict] = {}

        def _org(org_id: int) -> dict:
            return result.setdefault(
                org_id,
                {"total": 0, "total_open": 0, "escalated": 0, "sla_breached": 0,
                 "by_status": {}, "by_priority": {}},
            )

        status_rows = await self.session.execute(
            select(Complaint.org_id, Complaint.status, func.count(Complaint.complaint_id))
            .group_by(Complaint.org_id, Complaint.status)
        )
        for org_id, status, count in status_rows.all():
            o = _org(int(org_id))
            o["by_status"][str(status)] = int(count)
            o["total"] += int(count)
            if status not in _CLOSED_STATUSES:
                o["total_open"] += int(count)
            if status == "Escalated":
                o["escalated"] += int(count)

        priority_rows = await self.session.execute(
            select(Complaint.org_id, Complaint.priority, func.count(Complaint.complaint_id))
            .group_by(Complaint.org_id, Complaint.priority)
        )
        for org_id, priority, count in priority_rows.all():
            _org(int(org_id))["by_priority"][str(priority)] = int(count)

        breach_rows = await self.session.execute(
            select(Complaint.org_id, func.count(Complaint.complaint_id))
            .where(
                Complaint.resolution_due_at.is_not(None),
                Complaint.resolution_due_at < now,
                Complaint.status.not_in(_CLOSED_STATUSES + ("Escalated",)),
            )
            .group_by(Complaint.org_id)
        )
        for org_id, count in breach_rows.all():
            _org(int(org_id))["sla_breached"] = int(count)

        return result

    async def analytics_feedback(
        self, org_id: int | None, *, date_from: datetime | None = None, date_to: datetime | None = None,
        priority: str | None = None, type: str | None = None, team: str | None = None,
    ) -> list[tuple]:
        stmt = (
            select(Feedback.rating, Complaint.assigned_team_name, Complaint.org_id, Feedback.created_at)
            .join(Complaint, Feedback.complaint_id == Complaint.complaint_id)
        )
        stmt = self._analytics_filter(stmt, org_id, date_from, date_to, priority, type, team)
        return list((await self.session.execute(stmt)).all())

    async def analytics_resolved(
        self, org_id: int | None, *, date_from: datetime | None = None, date_to: datetime | None = None,
        priority: str | None = None, type: str | None = None, team: str | None = None,
    ) -> list[tuple]:
        stmt = select(
            Complaint.priority, Complaint.created_at, Complaint.resolved_at, Complaint.resolution_due_at,
        ).where(Complaint.resolved_at.is_not(None))
        stmt = self._analytics_filter(stmt, org_id, date_from, date_to, priority, type, team)
        return list((await self.session.execute(stmt)).all())

    async def analytics_volume(
        self, org_id: int | None, since: datetime, *, date_to: datetime | None = None,
        priority: str | None = None, type: str | None = None, team: str | None = None,
    ) -> dict[str, int]:
        day = func.date(Complaint.created_at)
        stmt = select(day, func.count(Complaint.complaint_id)).where(Complaint.created_at >= since)
        if date_to is not None:
            stmt = stmt.where(Complaint.created_at <= date_to)
        stmt = self._analytics_filter(stmt, org_id, None, None, priority, type, team, skip_dates=True)
        stmt = stmt.group_by(day)
        return {str(d): int(c) for d, c in (await self.session.execute(stmt)).all()}

    def _analytics_filter(self, stmt, org_id, date_from, date_to, priority, type, team, skip_dates=False):
        if org_id is not None:
            stmt = stmt.where(Complaint.org_id == org_id)
        if not skip_dates and date_from is not None:
            stmt = stmt.where(Complaint.created_at >= date_from)
        if not skip_dates and date_to is not None:
            stmt = stmt.where(Complaint.created_at <= date_to)
        if priority:
            stmt = stmt.where(Complaint.priority == priority)
        if type:
            stmt = stmt.where(Complaint.type == type)
        if team:
            stmt = stmt.where(Complaint.assigned_team_name == team)
        return stmt

    async def list_overdue(self, now: datetime) -> list[Complaint]:
        """Open complaints past their resolution SLA and not yet escalated/closed."""
        stmt = (
            select(Complaint)
            .options(joinedload(Complaint.citizen))
            .where(
                Complaint.resolution_due_at.is_not(None),
                Complaint.resolution_due_at < now,
                Complaint.status.not_in(("Resolved", "Closed", "Escalated")),
            )
            .order_by(Complaint.resolution_due_at)
        )
        return list((await self.session.execute(stmt)).unique().scalars().all())

    async def nearby(
        self,
        *,
        org_id: int,
        lat: float,
        lng: float,
        radius_m: float,
        type: str | None = None,
        open_only: bool = False,
        since: datetime | None = None,
        exclude_id: str | None = None,
    ) -> list[Complaint]:
        """Bounding-box candidates around a point for the same organization.

        This is intentionally a coarse prefilter — geo-priority-service applies the
        precise haversine distance. Optional same-type / still-open / since filters
        support duplicate (same type, open) vs cluster (any type, time window) queries.
        """
        min_lat, max_lat, min_lng, max_lng = bounding_box(lat, lng, radius_m)
        stmt = (
            select(Complaint)
            .where(
                Complaint.org_id == org_id,
                Complaint.latitude.is_not(None),
                Complaint.longitude.is_not(None),
                Complaint.latitude.between(min_lat, max_lat),
                Complaint.longitude.between(min_lng, max_lng),
            )
            .order_by(Complaint.created_at.desc())
        )
        if type is not None:
            stmt = stmt.where(Complaint.type == type)
        if open_only:
            stmt = stmt.where(Complaint.status.not_in(_CLOSED_STATUSES))
        if since is not None:
            stmt = stmt.where(Complaint.created_at >= since)
        if exclude_id is not None:
            stmt = stmt.where(Complaint.complaint_id != exclude_id)
        return list((await self.session.execute(stmt)).scalars().all())
