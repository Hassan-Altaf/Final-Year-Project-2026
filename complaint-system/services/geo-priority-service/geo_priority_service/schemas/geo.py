from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReverseGeocodeRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class ReverseGeocodeResponse(BaseModel):
    lat: float
    lng: float
    address: str | None = None
    display_name: str | None = None
    source: str  # nominatim | cache | unavailable


class ForwardGeocodeRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)


class ForwardGeocodeResponse(BaseModel):
    lat: float
    lng: float
    address: str | None = None
    display_name: str | None = None
    source: str  # nominatim | cache | unavailable


# --- Duplicate detection (FR-13) --------------------------------------------- #
class DuplicateCheckRequest(BaseModel):
    org_id: int
    type: str = Field(min_length=1, max_length=50)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class DuplicateMatch(BaseModel):
    complaint_id: str
    distance_m: float
    status: str | None = None
    created_at: str | None = None
    type: str | None = None


class DuplicateResponse(BaseModel):
    is_duplicate: bool
    match: DuplicateMatch | None = None


# --- Cluster detection (FR-22) ----------------------------------------------- #
class DetectClusterRequest(BaseModel):
    complaint_id: str


class ClusterResult(BaseModel):
    clustered: bool
    cluster_id: int | None = None
    complaint_count: int | None = None
    members_bumped: list[str] | None = None
    center_lat: float | None = None
    center_lng: float | None = None
    reason: str | None = None


class ClusterAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    cluster_id: int
    org_id: int
    center_lat: float
    center_lng: float
    radius_m: int
    complaint_count: int
    complaint_ids: list[str] = []
    detected_at: datetime
    resolved: bool
    updated_at: datetime
