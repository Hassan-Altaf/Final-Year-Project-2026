from datetime import datetime, timezone
from types import SimpleNamespace

from complaint_service.services.pdf_generator import build_pdf


def test_pdf_generated(tmp_path) -> None:
    complaint = SimpleNamespace(
        complaint_id="LESCO-2026-00001",
        type="power_failure",
        type_label="Power Failure / Outage",
        description="No electricity in my street since this morning.",
        status="Submitted",
        priority="High",
        emergency=False,
        location_address="House 12, Johar Town, Lahore",
        fields=[{"name": "duration", "label": "Duration", "value": "3 hours"}],
        created_at=datetime.now(timezone.utc),
    )
    citizen = SimpleNamespace(name="Hassan Altaf", phone="03001234567", email=None)
    out = tmp_path / "complaint.pdf"

    build_pdf(out, org_name="LESCO", complaint=complaint, citizen=citizen)

    assert out.exists()
    assert out.stat().st_size > 500  # a real PDF, not empty


def test_pdf_emergency_banner(tmp_path) -> None:
    complaint = SimpleNamespace(
        complaint_id="SNGPL-2026-00001", type="gas_leakage", type_label="Gas Leakage",
        description="Smell of gas.", status="Submitted", priority="Critical", emergency=True,
        location_address="Street 7", fields=[], created_at=datetime.now(timezone.utc),
    )
    citizen = SimpleNamespace(name="Asim", phone="03007654321", email="a@b.com")
    out = tmp_path / "gas.pdf"
    build_pdf(out, org_name="SNGPL", complaint=complaint, citizen=citizen)
    assert out.exists() and out.stat().st_size > 500
