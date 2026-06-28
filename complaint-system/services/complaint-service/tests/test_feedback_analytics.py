"""Pure-function tests for PDF authorization + analytics helpers (no DB)."""

import pytest

from cs_common.errors import ForbiddenError
from cs_common.identity import Identity
from complaint_service.models.complaint import Complaint
from complaint_service.services import complaint_service as svc


def _complaint(org_id: int = 2, token: str | None = "secret-token") -> Complaint:
    c = Complaint()
    c.org_id = org_id
    c.access_token = token
    return c


def test_pdf_valid_token_allowed() -> None:
    svc._authorize_pdf(_complaint(token="abc"), "abc", None)  # no raise


def test_pdf_wrong_token_rejected() -> None:
    with pytest.raises(ForbiddenError):
        svc._authorize_pdf(_complaint(token="abc"), "wrong", None)


def test_pdf_no_credentials_rejected() -> None:
    with pytest.raises(ForbiddenError):
        svc._authorize_pdf(_complaint(), None, None)


def test_pdf_officer_same_org_allowed() -> None:
    svc._authorize_pdf(_complaint(org_id=2), None, Identity(user_id=1, role="AUTHORITY_OFFICER", org_id=2))


def test_pdf_officer_other_org_rejected() -> None:
    with pytest.raises(ForbiddenError):
        svc._authorize_pdf(_complaint(org_id=2), None, Identity(user_id=1, role="AUTHORITY_OFFICER", org_id=3))


def test_pdf_admin_allowed_any_org() -> None:
    svc._authorize_pdf(_complaint(org_id=9), None, Identity(user_id=1, role="ADMIN", org_id=None))


def test_avg_helper() -> None:
    assert svc._avg([4.0, 5.0, 3.0]) == 4.0
    assert svc._avg([]) == 0.0


def test_grouped_satisfaction() -> None:
    groups = svc._grouped_satisfaction([("Alpha", 5), ("Alpha", 3), ("Bravo", 4)])
    by_label = {g.label: g for g in groups}
    assert by_label["Alpha"].average == 4.0 and by_label["Alpha"].count == 2
    assert by_label["Bravo"].average == 4.0 and by_label["Bravo"].count == 1
    # Sorted by count descending.
    assert groups[0].label == "Alpha"
