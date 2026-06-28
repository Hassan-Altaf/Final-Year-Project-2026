"""Admin-only oversight endpoints (FR-30): the admin-action audit log."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..core.deps import SessionDep, require_admin
from ..schemas.audit import AdminLogOut
from ..services import audit_service

router = APIRouter(tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/admin-logs", response_model=list[AdminLogOut], summary="Admin-action audit log (FR-30)")
async def admin_logs(
    session: SessionDep, action: str | None = None, org_id: int | None = None, limit: int = 200
) -> list[AdminLogOut]:
    entries = await audit_service.list_logs(session, action=action, org_id=org_id, limit=min(max(limit, 1), 500))
    return [AdminLogOut.model_validate(e) for e in entries]
