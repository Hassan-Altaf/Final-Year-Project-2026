"""Shared priority + SLA policy (cs_common.sla) and the geo scoring wrapper."""

from datetime import datetime, timedelta, timezone

from cs_common import sla
from geo_priority_service.services import scoring


def test_sla_matrix_matches_fyp_table() -> None:
    assert sla.sla_hours("Critical") == (1, 6)
    assert sla.sla_hours("High") == (4, 24)
    assert sla.sla_hours("Medium") == (12, 48)
    assert sla.sla_hours("Low") == (24, 72)


def test_raise_priority_caps_at_critical() -> None:
    assert sla.raise_priority("Low") == "Medium"
    assert sla.raise_priority("High") == "Critical"
    assert sla.raise_priority("Critical") == "Critical"
    assert sla.raise_priority("Low", 2) == "High"


def test_sla_deadlines_math() -> None:
    created = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    response_due, resolution_due = sla.sla_deadlines("High", created)
    assert response_due == created + timedelta(hours=4)
    assert resolution_due == created + timedelta(hours=24)


def test_field_signal_bump() -> None:
    assert sla.field_signal_bump([{"name": "severity", "value": "severe"}]) == 1
    assert sla.field_signal_bump([{"name": "severity", "value": "minor"}]) == 0
    assert sla.field_signal_bump([{"name": "duration", "value": "3 days"}]) == 1
    assert sla.field_signal_bump([{"name": "duration", "value": "2 days"}]) == 0  # < 3 days
    # Severe AND long-running stack (still capped downstream).
    assert sla.field_signal_bump(
        [{"value": "severe"}, {"name": "since", "value": "2 weeks"}]
    ) == 2


def test_final_priority_combines_signals_and_cluster() -> None:
    assert sla.final_priority("Medium", fields=[{"value": "severe"}]) == "High"
    assert sla.final_priority("Medium", cluster_bump=1) == "High"
    # Field bump + cluster bump, capped at Critical.
    assert sla.final_priority("High", fields=[{"value": "severe"}], cluster_bump=1) == "Critical"


def test_geo_scoring_wrapper() -> None:
    assert scoring.compute_priority("Medium", cluster_member=True) == "High"
    assert scoring.compute_priority("Medium", cluster_member=False) == "Medium"
    assert scoring.bumped_for_cluster("Medium") == "High"
    assert scoring.bumped_for_cluster("Critical") == "Critical"
