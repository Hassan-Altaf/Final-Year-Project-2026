"""Priority scoring (FR-22) — the geo-priority view over the shared policy.

The actual ladder, field-signal heuristic and SLA matrix live in cs_common.sla so
every service agrees. This thin module is the geo-priority "priority engine":
it composes the KB base priority, collected-field signals, and a cluster bump.
"""

from __future__ import annotations

from typing import Iterable, Mapping

from cs_common import sla


def compute_priority(
    base_priority: str, *, fields: Iterable[Mapping] | None = None, cluster_member: bool = False
) -> str:
    """Final priority for a complaint: KB base, raised by field signals (severity /
    long duration) and, if it belongs to a cluster, one extra level."""
    return sla.final_priority(base_priority, fields=fields, cluster_bump=1 if cluster_member else 0)


def bumped_for_cluster(current_priority: str, levels: int = 1) -> str:
    """Raise an existing member's priority when it joins a cluster (capped at Critical)."""
    return sla.raise_priority(current_priority, levels)
