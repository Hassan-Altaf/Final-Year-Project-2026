from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OrganizationBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    short_name: str


class OrganizationOut(OrganizationBrief):
    domain: str
    helpline: str | None = None
    logo_path: str | None = None


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    short_name: str = Field(min_length=2, max_length=20)
    domain: str = Field(min_length=2, max_length=50)
    helpline: str | None = Field(default=None, max_length=20)
    logo_path: str | None = Field(default=None, max_length=255)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    domain: str | None = Field(default=None, min_length=2, max_length=50)
    helpline: str | None = Field(default=None, max_length=20)
    logo_path: str | None = Field(default=None, max_length=255)
