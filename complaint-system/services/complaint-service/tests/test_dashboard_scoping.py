"""RBAC org-scoping for the dashboard endpoints (FR-21): officers are pinned to
their own organization; admins may target any org."""

from complaint_service.api.complaints_router import _scope_org
from cs_common.identity import Identity


def test_officer_is_pinned_to_own_org() -> None:
    officer = Identity(user_id=7, role="AUTHORITY_OFFICER", org_id=2)
    assert _scope_org(officer, None) == 2
    # An officer cannot widen scope by passing another org_id.
    assert _scope_org(officer, 99) == 2


def test_field_team_is_pinned_to_own_org() -> None:
    team = Identity(user_id=9, role="FIELD_TEAM", org_id=3)
    assert _scope_org(team, 1) == 3


def test_admin_may_target_any_org() -> None:
    admin = Identity(user_id=1, role="ADMIN", org_id=None)
    assert _scope_org(admin, 5) == 5
    assert _scope_org(admin, None) is None
