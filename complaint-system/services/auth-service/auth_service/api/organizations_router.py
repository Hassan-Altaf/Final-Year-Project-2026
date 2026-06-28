from __future__ import annotations

from fastapi import APIRouter, Depends

from ..core.deps import SessionDep, allow_internal_or_user, require_admin
from ..models.user import User
from ..schemas.organization import OrganizationCreate, OrganizationOut, OrganizationUpdate
from ..services import audit_service, organization_service

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get(
    "",
    response_model=list[OrganizationOut],
    dependencies=[Depends(allow_internal_or_user)],
    summary="List organizations",
)
async def list_organizations(session: SessionDep) -> list[OrganizationOut]:
    orgs = await organization_service.list_organizations(session)
    return [OrganizationOut.model_validate(o) for o in orgs]


@router.post(
    "",
    response_model=OrganizationOut,
    status_code=201,
    summary="Create an organization (admin)",
)
async def create_organization(
    payload: OrganizationCreate, session: SessionDep, admin: User = Depends(require_admin)
) -> OrganizationOut:
    org = await organization_service.create_organization(session, payload)
    await audit_service.record(
        session, actor=admin, action="org.created", target_type="organization",
        target_id=str(org.id), org_id=org.id, detail=f"{org.short_name} — {org.name}",
    )
    return OrganizationOut.model_validate(org)


@router.patch(
    "/{org_id}",
    response_model=OrganizationOut,
    summary="Update an organization (admin)",
)
async def update_organization(
    org_id: int, payload: OrganizationUpdate, session: SessionDep, admin: User = Depends(require_admin)
) -> OrganizationOut:
    org = await organization_service.update_organization(session, org_id, payload)
    await audit_service.record(
        session, actor=admin, action="org.updated", target_type="organization",
        target_id=str(org.id), org_id=org.id, detail=org.name,
    )
    return OrganizationOut.model_validate(org)
