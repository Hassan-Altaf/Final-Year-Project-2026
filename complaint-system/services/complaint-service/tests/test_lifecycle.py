import pytest

from complaint_service.services.lifecycle import assert_transition
from cs_common.errors import ConflictError, ValidationAppError


def test_valid_transitions() -> None:
    assert_transition("Submitted", "Assigned")
    assert_transition("Assigned", "In Progress")
    assert_transition("In Progress", "Resolved")
    assert_transition("Resolved", "Closed")
    assert_transition("In Progress", "Escalated")


def test_invalid_transitions_raise() -> None:
    with pytest.raises(ConflictError):
        assert_transition("Submitted", "Resolved")  # must pass through In Progress
    with pytest.raises(ConflictError):
        assert_transition("Closed", "In Progress")  # terminal


def test_unknown_status_raises() -> None:
    with pytest.raises(ValidationAppError):
        assert_transition("Submitted", "Frozen")
