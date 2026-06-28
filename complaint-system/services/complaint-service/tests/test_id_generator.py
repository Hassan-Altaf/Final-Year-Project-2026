from complaint_service.services.id_generator import format_complaint_id


def test_complaint_id_format() -> None:
    assert format_complaint_id("LESCO", 2026, 1) == "LESCO-2026-00001"
    assert format_complaint_id("WASA", 2026, 42) == "WASA-2026-00042"
    assert format_complaint_id("SNGPL", 2026, 12345) == "SNGPL-2026-12345"
