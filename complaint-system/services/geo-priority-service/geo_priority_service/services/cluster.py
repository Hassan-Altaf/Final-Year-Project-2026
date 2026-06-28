"""CLUSTER detection (FR-22) — authority-side analytics.

Rule (deliberately distinct from duplicate detection): when N+ (default 3)
complaints to the SAME organization fall within the cluster radius (500 m) over a
recent time window (24 h), they form an area incident. We create/update a
CLUSTER_ALERT and bump each member's priority by one level (recomputing its SLA).

Triggered both by a best-effort direct call from complaint-service after creation
and by the complaint.created Redis event — both idempotent (members already
flagged are not bumped again; an existing nearby alert is updated, not duplicated).
"""

from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.events import publish_event

from ..config import get_settings
from ..models.base import utcnow
from ..models.cluster_alert import ClusterAlert
from ..repositories.cluster_repo import ClusterRepository
from . import clients, scoring
from .distance import centroid, haversine_m

logger = logging.getLogger("cs.geo.cluster")
settings = get_settings()

GEO_CHANNEL = "events:geo"


def members_within(candidates: list[dict], lat: float, lng: float, radius_m: float) -> list[dict]:
    """Candidates genuinely within radius_m of (lat, lng). Pure (testable)."""
    members = []
    for cand in candidates:
        clat, clng = cand.get("latitude"), cand.get("longitude")
        if clat is None or clng is None:
            continue
        if haversine_m(lat, lng, float(clat), float(clng)) <= radius_m:
            members.append(cand)
    return members


def _dedupe(members: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for m in members:
        seen.setdefault(m["complaint_id"], m)
    return list(seen.values())


async def _upsert_alert(
    repo: ClusterRepository, *, org_id: int, center: tuple[float, float], radius_m: float,
    count: int, ids: list[str],
) -> ClusterAlert:
    """Update the nearest active alert for this org if one overlaps, else create one."""
    for alert in await repo.list_active(org_id):
        if haversine_m(center[0], center[1], float(alert.center_lat), float(alert.center_lng)) <= radius_m:
            alert.center_lat, alert.center_lng = center
            alert.complaint_count = count
            alert.complaint_ids = ids
            alert.updated_at = utcnow()
            return alert
    alert = ClusterAlert(
        org_id=org_id, center_lat=center[0], center_lng=center[1],
        radius_m=int(radius_m), complaint_count=count, complaint_ids=ids, detected_at=utcnow(),
    )
    return await repo.add(alert)


async def detect_for_complaint(session: AsyncSession, complaint_id: str) -> dict:
    """Run cluster detection seeded by one complaint. Idempotent."""
    trigger = await clients.get_complaint(complaint_id)
    if not trigger or trigger.get("latitude") is None or trigger.get("longitude") is None:
        return {"clustered": False, "reason": "no_location"}

    org_id = trigger["org_id"]
    lat, lng = float(trigger["latitude"]), float(trigger["longitude"])
    radius_m = settings.geo_cluster_radius_m
    cutoff = utcnow() - timedelta(hours=settings.geo_cluster_window_hours)

    # Related = same organization, any type, within the recent window.
    candidates = await clients.nearby(org_id=org_id, lat=lat, lng=lng, radius_m=radius_m, since=cutoff)
    members = _dedupe([trigger, *members_within(candidates, lat, lng, radius_m)])

    if len(members) < settings.geo_cluster_min_count:
        return {"clustered": False, "complaint_count": len(members)}

    points = [(float(m["latitude"]), float(m["longitude"])) for m in members]
    center = centroid(points)
    ids = [m["complaint_id"] for m in members]

    repo = ClusterRepository(session)
    alert = await _upsert_alert(
        repo, org_id=org_id, center=center, radius_m=radius_m, count=len(members), ids=ids
    )

    # Bump only members not already flagged (idempotent — avoids re-bumping on re-runs).
    bumped: list[str] = []
    for member in members:
        if member.get("cluster_flag"):
            continue
        new_priority = scoring.bumped_for_cluster(
            member.get("priority", "Medium"), settings.geo_cluster_priority_bump
        )
        await clients.set_cluster(member["complaint_id"], cluster_flag=True, priority=new_priority)
        bumped.append(member["complaint_id"])

    await session.commit()

    await publish_event(
        settings.redis_url, GEO_CHANNEL,
        {"event": "cluster.detected", "cluster_id": alert.cluster_id, "org_id": org_id,
         "complaint_count": len(members), "members_bumped": bumped},
    )
    logger.info("cluster_detected org=%s count=%s bumped=%s", org_id, len(members), len(bumped))
    return {
        "clustered": True, "cluster_id": alert.cluster_id, "complaint_count": len(members),
        "members_bumped": bumped, "center_lat": center[0], "center_lng": center[1],
    }
