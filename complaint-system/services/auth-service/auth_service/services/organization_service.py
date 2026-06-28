from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from cs_common.errors import ConflictError, NotFoundError

from ..models.organization import Organization
from ..repositories.organization_repo import OrganizationRepository
from ..schemas.organization import OrganizationCreate, OrganizationUpdate


async def list_organizations(session: AsyncSession) -> list[Organization]:
    return await OrganizationRepository(session).list()


async def create_organization(session: AsyncSession, data: OrganizationCreate) -> Organization:
    repo = OrganizationRepository(session)
    if await repo.get_by_short_name(data.short_name) is not None:
        raise ConflictError("An organization with this short name already exists.")
    org = Organization(
        name=data.name,
        short_name=data.short_name,
        domain=data.domain,
        helpline=data.helpline,
        logo_path=data.logo_path,
    )
    await repo.add(org)
    await session.commit()
    return org


async def update_organization(
    session: AsyncSession, org_id: int, data: OrganizationUpdate
) -> Organization:
    repo = OrganizationRepository(session)
    org = await repo.get_by_id(org_id)
    if org is None:
        raise NotFoundError("Organization not found.")
    if data.name is not None:
        org.name = data.name
    if data.domain is not None:
        org.domain = data.domain
    if data.helpline is not None:
        org.helpline = data.helpline
    if data.logo_path is not None:
        org.logo_path = data.logo_path
    await session.commit()
    return org
