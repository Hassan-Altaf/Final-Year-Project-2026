"""Internal service-to-service endpoints (X-Internal-Key only; never via gateway).

notification-service uses this to find which officers/admins to email for a
cluster alert or an SLA escalation.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from cs_common.identity import Identity, require_internal

from ..config import get_settings
from ..core.deps import SessionDep
from ..schemas.user import OfficerOut
from ..services import user_service

router = APIRouter(prefix="/internal", tags=["internal"])

require_internal_caller = require_internal(get_settings().internal_api_key)
InternalDep = Annotated[Identity, Depends(require_internal_caller)]


@router.get("/officers", response_model=list[OfficerOut], summary="Officers + admins for notification routing")
async def officers(session: SessionDep, _: InternalDep, org_id: int | None = None) -> list[OfficerOut]:
    """Active AUTHORITY_OFFICERs of the org plus all ADMINs (org-agnostic seniors)."""
    selected: dict[int, OfficerOut] = {}
    if org_id is not None:
        for u in await user_service.list_users(session, org_id=org_id, role="AUTHORITY_OFFICER", is_active=True):
            selected[u.id] = OfficerOut.model_validate(u)
    for u in await user_service.list_users(session, role="ADMIN", is_active=True):
        selected[u.id] = OfficerOut.model_validate(u)
    return list(selected.values())


@router.get("/field-teams", response_model=list[OfficerOut], summary="Field teams of an org (for assignment, FR-24)")
async def field_teams(session: SessionDep, _: InternalDep, org_id: int) -> list[OfficerOut]:
    users = await user_service.list_users(session, org_id=org_id, role="FIELD_TEAM", is_active=True)
    return [OfficerOut.model_validate(u) for u in users]
