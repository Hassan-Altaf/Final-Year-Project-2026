"""DUPLICATE detection (FR-13) — submit-time, per citizen.

Rule (deliberately distinct from clustering): a duplicate is the nearest complaint
of the SAME exact type that is STILL OPEN and within the duplicate radius (500 m).
Used before a citizen submits, so they can follow the existing one instead.
"""

from __future__ import annotations

from .distance import haversine_m


def nearest_within(
    candidates: list[dict], lat: float, lng: float, radius_m: float
) -> tuple[dict, float] | None:
    """Nearest candidate within radius_m, with its distance. Pure (testable)."""
    best: tuple[dict, float] | None = None
    for cand in candidates:
        clat, clng = cand.get("latitude"), cand.get("longitude")
        if clat is None or clng is None:
            continue
        dist = haversine_m(lat, lng, float(clat), float(clng))
        if dist <= radius_m and (best is None or dist < best[1]):
            best = (cand, dist)
    return best


async def check_duplicate(*, org_id: int, type: str, lat: float, lng: float, radius_m: float) -> dict:
    """Find a same-type, still-open complaint within radius. Returns
    {is_duplicate, match?}. match = {complaint_id, distance_m, status, created_at, type}."""
    from . import clients  # local import keeps this module easy to unit-test

    candidates = await clients.nearby(
        org_id=org_id, lat=lat, lng=lng, radius_m=radius_m, type=type, open_only=True
    )
    found = nearest_within(candidates, lat, lng, radius_m)
    if found is None:
        return {"is_duplicate": False, "match": None}
    cand, dist = found
    return {
        "is_duplicate": True,
        "match": {
            "complaint_id": cand["complaint_id"],
            "distance_m": round(dist, 1),
            "status": cand.get("status"),
            "created_at": cand.get("created_at"),
            "type": cand.get("type"),
        },
    }
