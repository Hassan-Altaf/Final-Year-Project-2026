from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from ..core.roles import UserRole
from .organization import OrganizationBrief


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: str | None = None
    role: UserRole
    org_id: int | None = None
    is_active: bool
    created_at: datetime
    organization: OrganizationBrief | None = None


class OfficerOut(BaseModel):
    """Minimal staff projection for internal notification routing (no relationships)."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role: UserRole
    org_id: int | None = None


class UserCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    org_id: int | None = None


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    role: UserRole | None = None
    org_id: int | None = None
    is_active: bool | None = None
