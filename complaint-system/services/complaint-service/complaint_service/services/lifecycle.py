"""Complaint status lifecycle and allowed transitions (activity diagram)."""

from __future__ import annotations

from cs_common.errors import ConflictError, ValidationAppError

from ..models.base import STATUSES

# Allowed transitions per current status.
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Submitted": {"Assigned", "In Progress", "Escalated", "Closed"},
    "Assigned": {"In Progress", "Escalated", "Closed"},
    "In Progress": {"Resolved", "Escalated", "Closed"},
    "Resolved": {"Closed", "In Progress"},  # reopen if not actually fixed
    "Escalated": {"Assigned", "In Progress", "Resolved", "Closed"},
    "Closed": set(),  # terminal
}


def assert_transition(from_status: str, to_status: str) -> None:
    if to_status not in STATUSES:
        raise ValidationAppError(f"Unknown status '{to_status}'.")
    if to_status not in ALLOWED_TRANSITIONS.get(from_status, set()):
        allowed = ", ".join(sorted(ALLOWED_TRANSITIONS.get(from_status, set()))) or "(none — terminal)"
        raise ConflictError(
            f"Cannot move a complaint from '{from_status}' to '{to_status}'. Allowed: {allowed}."
        )
