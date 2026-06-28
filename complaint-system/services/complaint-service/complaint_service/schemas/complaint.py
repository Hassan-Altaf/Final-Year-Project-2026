from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from .status import StatusHistoryOut


class CitizenIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=20)
    email: str | None = None


class FieldAnswer(BaseModel):
    name: str
    label: str
    value: str


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=300)


class FeedbackOut(BaseModel):
    rating: int
    comments: str | None = None
    submitted_at: datetime


class ComplaintCreate(BaseModel):
    org_id: int
    type: str = Field(min_length=1, max_length=50)
    type_label: str | None = None
    priority: str = "Medium"
    description: str = Field(min_length=1)
    emergency: bool = False
    language: str = "en"  # 'en' | 'ur' — drives bilingual notifications
    citizen: CitizenIn
    fields: list[FieldAnswer] = Field(default_factory=list)
    # Location + photo (captured in the chat; the complaint columns were nullable).
    latitude: float | None = None
    longitude: float | None = None
    location_method: str | None = None  # 'gps' | 'pin' | 'manual'
    location_address: str | None = None
    photo_path: str | None = None
    photo_verified: bool | None = None


class CreateResponse(BaseModel):
    complaint_id: str
    status: str
    priority: str
    pdf_url: str
    safety_instructions: str | None = None
    response_due_at: datetime | None = None
    resolution_due_at: datetime | None = None


class ComplaintGeoOut(BaseModel):
    """Compact geo/priority projection consumed by geo-priority-service (internal)."""
    model_config = ConfigDict(from_attributes=True)
    complaint_id: str
    org_id: int
    type: str
    type_label: str | None = None
    status: str
    priority: str
    emergency: bool
    latitude: float | None = None
    longitude: float | None = None
    cluster_flag: bool
    created_at: datetime


class SubscribeIn(BaseModel):
    phone: str = Field(min_length=7, max_length=20)
    name: str | None = Field(default=None, max_length=100)


class SubscribeOut(BaseModel):
    complaint_id: str
    phone: str
    created: bool  # False if the citizen was already subscribed (idempotent)


class ClusterPatchIn(BaseModel):
    """Internal cluster-membership update from geo-priority-service."""
    cluster_flag: bool = True
    priority: str | None = None  # if set, the complaint's SLA deadlines are recomputed


class OverdueComplaint(BaseModel):
    """A complaint past its resolution SLA, for the escalation scheduler (internal)."""
    complaint_id: str
    org_id: int
    priority: str
    language: str
    status: str
    type_label: str | None = None
    resolution_due_at: datetime | None = None
    citizen: CitizenOut


class SubscriberInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    phone: str
    name: str | None = None


class EscalateResult(BaseModel):
    complaint_id: str
    escalated: bool  # False if it was already escalated/closed (idempotent no-op)
    status: str


class CitizenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    phone: str
    email: str | None = None


class ComplaintOut(BaseModel):
    complaint_id: str
    org_id: int
    type: str
    type_label: str | None = None
    description: str
    status: str
    priority: str
    emergency: bool
    location_address: str | None = None
    photo_path: str | None = None
    photo_verified: bool | None = None
    cluster_flag: bool
    latitude: float | None = None
    longitude: float | None = None
    location_method: str | None = None
    language: str = "en"
    assigned_team_id: int | None = None
    assigned_team_name: str | None = None
    pdf_url: str | None = None
    fields: list[FieldAnswer]
    citizen: CitizenOut
    created_at: datetime
    updated_at: datetime
    response_due_at: datetime | None = None
    resolution_due_at: datetime | None = None
    resolved_at: datetime | None = None
    feedback: FeedbackOut | None = None
    status_history: list[StatusHistoryOut]


class ComplaintSummary(BaseModel):
    """Compact row for the dashboard inbox."""
    model_config = ConfigDict(from_attributes=True)
    complaint_id: str
    org_id: int
    type: str
    type_label: str | None = None
    status: str
    priority: str
    emergency: bool = False
    cluster_flag: bool = False
    assigned_team_name: str | None = None
    created_at: datetime
    response_due_at: datetime | None = None
    resolution_due_at: datetime | None = None


class PaginatedComplaints(BaseModel):
    items: list[ComplaintSummary]
    total: int
    page: int
    page_size: int


class ComplaintMapPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    complaint_id: str
    latitude: float
    longitude: float
    priority: str
    status: str
    type_label: str | None = None
    cluster_flag: bool = False
    emergency: bool = False


class TrendPoint(BaseModel):
    date: str   # YYYY-MM-DD
    count: int


class ComplaintStats(BaseModel):
    total: int
    total_open: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
    escalated: int
    sla_breached: int
    sla_at_risk: int
    trend: list[TrendPoint]


class FieldTeamOut(BaseModel):
    id: int
    name: str
    email: str | None = None


class OrgOverview(BaseModel):
    org_id: int
    name: str
    short_name: str
    domain: str | None = None
    total: int = 0
    total_open: int = 0
    escalated: int = 0
    sla_breached: int = 0
    kb_documents: int = 0
    by_status: dict[str, int] = {}
    by_priority: dict[str, int] = {}


class AdminOverview(BaseModel):
    organizations: list[OrgOverview]
    total_complaints: int
    total_open: int
    total_escalated: int
    total_sla_breached: int
    total_kb_documents: int
    organization_count: int


# --- Analytics (FR-27 satisfaction + resolution performance) ----------------- #
class SatisfactionGroup(BaseModel):
    label: str
    average: float
    count: int


class SatisfactionStats(BaseModel):
    average: float
    count: int
    distribution: dict[str, int]   # "1".."5" -> count
    by_team: list[SatisfactionGroup] = []
    by_org: list[SatisfactionGroup] = []   # admin (cross-org) only


class ResolutionByPriority(BaseModel):
    priority: str
    avg_hours: float
    count: int


class ResolutionStats(BaseModel):
    avg_hours: float
    median_hours: float
    count: int
    by_priority: list[ResolutionByPriority] = []


class SlaStats(BaseModel):
    resolved: int
    met: int
    breached: int
    met_rate: float   # 0..1


class AnalyticsTrendPoint(BaseModel):
    date: str
    volume: int
    avg_rating: float | None = None


class AnalyticsOut(BaseModel):
    satisfaction: SatisfactionStats
    resolution: ResolutionStats
    sla: SlaStats
    trend: list[AnalyticsTrendPoint]


class AssignIn(BaseModel):
    team_id: int
