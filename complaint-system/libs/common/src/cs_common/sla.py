"""Shared priority & SLA policy (FR-22 priority, FR-26 SLA basis).

This is the SINGLE source of truth for:
  * the priority ladder (Low < Medium < High < Critical),
  * the SLA matrix (priority -> response / resolution durations), and
  * how a final priority is derived (KB base + field signals + cluster bump).

Every service imports from here so complaint-service (which sets a complaint's
priority + SLA deadlines at creation) and geo-priority-service (which bumps
priority for cluster members and recomputes their SLA) can never drift apart.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Iterable, Mapping

# Ascending severity. Index is used for raising/capping.
PRIORITIES: tuple[str, ...] = ("Low", "Medium", "High", "Critical")

# priority -> (response_hours, resolution_hours). Mirrors the FYP SLA table:
#   Critical 1h/6h, High 4h/24h, Medium 12h/48h, Low 24h/72h.
SLA_MATRIX: dict[str, tuple[int, int]] = {
    "Critical": (1, 6),
    "High": (4, 24),
    "Medium": (12, 48),
    "Low": (24, 72),
}

# Field answers that signal a high-severity situation (one bump).
SEVERE_ANSWERS = {"severe", "major", "critical", "serious", "emergency", "high"}


def normalize_priority(priority: str | None) -> str:
    """Coerce any value to a known priority (defaults to Medium)."""
    return priority if priority in SLA_MATRIX else "Medium"


def raise_priority(priority: str, levels: int = 1) -> str:
    """Raise a priority by N ladder steps, capped at Critical (never lowers)."""
    idx = PRIORITIES.index(normalize_priority(priority))
    return PRIORITIES[min(idx + max(levels, 0), len(PRIORITIES) - 1)]


def sla_hours(priority: str) -> tuple[int, int]:
    """(response_hours, resolution_hours) for a priority."""
    return SLA_MATRIX[normalize_priority(priority)]


def sla_deadlines(priority: str, created_at: datetime) -> tuple[datetime, datetime]:
    """(response_due_at, resolution_due_at) from a priority and a start time."""
    response_h, resolution_h = sla_hours(priority)
    return created_at + timedelta(hours=response_h), created_at + timedelta(hours=resolution_h)


def _looks_long_running(value: str) -> bool:
    """True if a free-text answer describes a long-running problem."""
    if any(word in value for word in ("week", "weeks", "month", "months")):
        return True
    match = re.search(r"(\d+)\s*day", value)  # "3 days", "5 day"
    return bool(match and int(match.group(1)) >= 3)


def field_signal_bump(fields: Iterable[Mapping] | None) -> int:
    """How many priority steps the collected answers justify (0, 1 or 2).

    KB-agnostic heuristic: a severe-sounding answer is one step; a clearly
    long-running problem is another. Caller caps the final result anyway.
    """
    severe = long_running = False
    for field in fields or []:
        value = str((field or {}).get("value", "")).strip().lower()
        if not value:
            continue
        if value in SEVERE_ANSWERS:
            severe = True
        if _looks_long_running(value):
            long_running = True
    return int(severe) + int(long_running)


def final_priority(base: str, *, fields: Iterable[Mapping] | None = None, cluster_bump: int = 0) -> str:
    """Final priority = KB base, raised by field signals and any cluster bump."""
    return raise_priority(base, field_signal_bump(fields) + max(cluster_bump, 0))
