"""Bilingual template rendering per event."""

from notification_service.services import templates

CTX = {"cid": "WASA-2026-00001", "type_label": "Water Leak", "priority": "High",
       "to_status": "Assigned", "count": 3, "org_id": 1}


def test_citizen_created_english() -> None:
    subject, body = templates.citizen_message("complaint.created", "en", CTX)
    assert "WASA-2026-00001" in subject and "WASA-2026-00001" in body
    assert "registered" in body.lower() and "High" in body


def test_citizen_created_roman_urdu() -> None:
    subject, body = templates.citizen_message("complaint.created", "ur", CTX)
    assert "darj" in body.lower()  # Roman Urdu wording
    assert "WASA-2026-00001" in body


def test_unknown_language_falls_back_to_english() -> None:
    _subject, body = templates.citizen_message("complaint.status_changed", "fr", CTX)
    assert "status" in body.lower() and "Assigned" in body


def test_status_changed_both_languages() -> None:
    assert "Assigned" in templates.citizen_message("complaint.status_changed", "en", CTX)[1]
    assert "Assigned" in templates.citizen_message("complaint.status_changed", "ur", CTX)[1]


def test_escalated_citizen_bilingual() -> None:
    assert "escalated" in templates.citizen_message("complaint.escalated", "en", CTX)[1].lower()
    assert "escalate" in templates.citizen_message("complaint.escalated", "ur", CTX)[1].lower()


def test_officer_messages_english() -> None:
    esc_subject, esc_body = templates.officer_message("complaint.escalated", CTX)
    assert "WASA-2026-00001" in esc_body and "SLA" in esc_body
    clu_subject, clu_body = templates.officer_message("cluster.detected", CTX)
    assert "3" in clu_subject and "cluster" in clu_body.lower()


def test_missing_keys_do_not_raise() -> None:
    # A sparse context must not blow up formatting.
    subject, body = templates.citizen_message("complaint.created", "en", {"cid": "X-1"})
    assert "X-1" in body
