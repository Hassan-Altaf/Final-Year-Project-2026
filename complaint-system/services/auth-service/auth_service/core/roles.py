from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    """Roles for people who log in. Citizens have no login (separate entity)."""

    ADMIN = "ADMIN"
    AUTHORITY_OFFICER = "AUTHORITY_OFFICER"
    FIELD_TEAM = "FIELD_TEAM"


ALL_ROLES = tuple(r.value for r in UserRole)
