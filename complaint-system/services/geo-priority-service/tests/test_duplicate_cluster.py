"""Duplicate vs cluster RULES are deliberately different (FR-13 vs FR-22).

These cover the pure decision helpers (no DB / network); the full async paths are
exercised by the cross-service e2e.
"""

from geo_priority_service.services import cluster, duplicate

# ~111 m east of the reference point (within 500 m).
NEAR = {"complaint_id": "WASA-2026-00001", "latitude": 31.5010, "longitude": 74.3500,
        "status": "Submitted", "type": "water_leak", "priority": "Medium", "cluster_flag": False}
# ~11 km north (outside 500 m).
FAR = {"complaint_id": "WASA-2026-09999", "latitude": 31.6000, "longitude": 74.3500,
       "status": "Submitted", "type": "water_leak", "priority": "Medium", "cluster_flag": False}

LAT, LNG = 31.5000, 74.3500


# --- DUPLICATE: same type, still open, nearest within radius ------------------ #
def test_duplicate_finds_nearest_within_radius() -> None:
    found = duplicate.nearest_within([FAR, NEAR], LAT, LNG, 500)
    assert found is not None
    match, dist = found
    assert match["complaint_id"] == NEAR["complaint_id"] and dist < 500


def test_duplicate_none_when_only_far() -> None:
    assert duplicate.nearest_within([FAR], LAT, LNG, 500) is None


# --- CLUSTER: any related (same-org) type within radius ----------------------- #
def test_cluster_members_within_radius() -> None:
    members = cluster.members_within([NEAR, FAR], LAT, LNG, 500)
    assert [m["complaint_id"] for m in members] == [NEAR["complaint_id"]]


def test_duplicate_and_cluster_use_different_rules() -> None:
    """Three nearby complaints of DIFFERENT types:
    - clustering counts all three (type-agnostic area incident);
    - duplicate detection only matches the same exact type (the type filter is applied
      by the nearby query, so nearest_within only ever sees same-type candidates).
    """
    a = {**NEAR, "complaint_id": "A", "type": "water_leak"}
    b = {**NEAR, "complaint_id": "B", "type": "low_pressure", "longitude": 74.35005}
    c = {**NEAR, "complaint_id": "C", "type": "contamination", "longitude": 74.35010}

    members = cluster.members_within([a, b, c], LAT, LNG, 500)
    assert len(members) == 3  # cluster ignores type

    same_type_only = [x for x in [a, b, c] if x["type"] == "water_leak"]
    dup = duplicate.nearest_within(same_type_only, LAT, LNG, 500)
    assert dup is not None and dup[0]["complaint_id"] == "A"  # duplicate is type-specific
