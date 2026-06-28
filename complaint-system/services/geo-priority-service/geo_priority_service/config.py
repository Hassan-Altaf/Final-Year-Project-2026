"""Geo & Priority Service settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "geo-priority-service"
SERVICE_DIR = Path(__file__).resolve().parents[1]


class GeoSettings(BaseServiceSettings):
    # Nominatim usage policy: descriptive UA + max ~1 request/second.
    geo_user_agent: str = "ComplaintManagementSystem/1.0 (FYP; contact: admin@cms.gov.pk)"
    geo_min_interval_seconds: float = 1.1
    geo_cache_ttl: int = 86400  # addresses are stable; cache a day
    geo_request_timeout: float = 6.0

    # Duplicate detection: same type, still-open, within this radius (FR-13).
    geo_duplicate_radius_m: float = 500.0
    # Cluster detection: N+ related (same-org) complaints within this radius & window (FR-22).
    geo_cluster_radius_m: float = 500.0
    geo_cluster_min_count: int = 3
    geo_cluster_window_hours: int = 24
    # Priority steps added to each member when a cluster forms.
    geo_cluster_priority_bump: int = 1
    # Subscribe to the complaint.created Redis event (the direct call is the primary path).
    geo_event_consumer_enabled: bool = True


@lru_cache
def get_settings() -> GeoSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port, GeoSettings)
