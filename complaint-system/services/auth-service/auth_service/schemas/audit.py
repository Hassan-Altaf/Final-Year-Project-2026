from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AdminLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_id: int | None = None
    actor_role: str | None = None
    action: str
    target_type: str | None = None
    target_id: str | None = None
    org_id: int | None = None
    detail: str | None = None
    created_at: datetime
