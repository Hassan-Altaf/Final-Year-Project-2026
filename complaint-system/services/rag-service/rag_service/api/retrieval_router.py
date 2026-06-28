from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from cs_common.identity import Identity, ensure_org_access

from ..core.deps import SessionDep, get_caller
from ..schemas.retrieval import RetrieveRequest, RetrieveResponse
from ..services import retrieval_service

router = APIRouter(tags=["retrieval"])

IdentityDep = Annotated[Identity, Depends(get_caller)]


@router.post(
    "/retrieve",
    response_model=RetrieveResponse,
    summary="Retrieve matched complaint types + structured field schemas",
)
async def retrieve(payload: RetrieveRequest, session: SessionDep, identity: IdentityDep) -> RetrieveResponse:
    # Officers may only query their own org; admins and internal services query any.
    ensure_org_access(identity, payload.org_id)
    return await retrieval_service.retrieve(
        session,
        org_id=payload.org_id,
        query=payload.query,
        complaint_type=payload.complaint_type,
        top_k=payload.top_k,
    )
