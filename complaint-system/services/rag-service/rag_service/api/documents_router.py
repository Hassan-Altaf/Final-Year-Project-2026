from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile

from cs_common.errors import ValidationAppError
from cs_common.identity import Identity

from ..config import get_settings
from ..core.deps import SessionDep, require_admin, require_internal_caller
from ..repositories.audit_repo import AuditRepository
from ..repositories.chunk_repo import ChunkRepository
from ..repositories.document_repo import DocumentRepository
from ..schemas.document import AuditLogOut, DocumentOut, IndexStats, ReindexResult
from ..services import indexing_service
from ..services.vector_store import get_vector_store

settings = get_settings()

router = APIRouter(tags=["knowledge-base"])

# Admin identity (also enforces admin-only access — FR-29).
AdminDep = Annotated[Identity, Depends(require_admin)]
InternalDep = Annotated[Identity, Depends(require_internal_caller)]


@router.get("/internal/kb-counts", summary="KB document counts per org (internal, for admin overview)")
async def kb_counts(session: SessionDep, _: InternalDep) -> dict[str, int]:
    counts = await DocumentRepository(session).count_by_org()
    return {str(org_id): count for org_id, count in counts.items()}


@router.post("/documents", response_model=DocumentOut, status_code=201, summary="Upload + index a KB document")
async def upload_document(
    session: SessionDep,
    admin: AdminDep,
    org_id: int = Form(...),
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
) -> DocumentOut:
    data = await file.read()
    max_bytes = settings.rag_max_upload_mb * 1024 * 1024
    if len(data) == 0:
        raise ValidationAppError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValidationAppError(f"File exceeds the {settings.rag_max_upload_mb} MB limit.")

    document = await indexing_service.add_document(
        session,
        org_id=org_id,
        title=(title or file.filename or "knowledge-document"),
        filename=file.filename,
        content_type=file.content_type,
        data=data,
        actor_id=admin.user_id,
        actor_role=admin.role,
    )
    return DocumentOut.model_validate(document)


@router.get("/documents", response_model=list[DocumentOut], summary="List KB documents")
async def list_documents(session: SessionDep, admin: AdminDep, org_id: int | None = None) -> list[DocumentOut]:
    documents = await DocumentRepository(session).list(org_id=org_id)
    return [DocumentOut.model_validate(d) for d in documents]


@router.delete("/documents/{document_id}", summary="Delete a document and re-index")
async def delete_document(document_id: int, session: SessionDep, admin: AdminDep) -> dict[str, object]:
    org_id = await indexing_service.delete_document(
        session, document_id, actor_id=admin.user_id, actor_role=admin.role
    )
    return {"success": True, "org_id": org_id}


@router.post("/reindex", response_model=ReindexResult, summary="Force-rebuild an organization's index")
async def reindex(session: SessionDep, admin: AdminDep, org_id: int) -> ReindexResult:
    chunks = await indexing_service.force_reindex(
        session, org_id, actor_id=admin.user_id, actor_role=admin.role
    )
    return ReindexResult(org_id=org_id, chunks=chunks)


@router.get("/index", response_model=IndexStats, summary="Index statistics for an organization")
async def index_stats(session: SessionDep, admin: AdminDep, org_id: int) -> IndexStats:
    documents = await DocumentRepository(session).count_for_org(org_id)
    chunks = await ChunkRepository(session).count_for_org(org_id)
    vectors = get_vector_store().vector_count(org_id)
    return IndexStats(org_id=org_id, documents=documents, chunks=chunks, vectors=vectors, indexed=vectors > 0)


@router.get("/audit", response_model=list[AuditLogOut], summary="Knowledge-base audit log (FR-30)")
async def audit_log(session: SessionDep, admin: AdminDep, org_id: int | None = None) -> list[AuditLogOut]:
    repo = AuditRepository(session)
    entries = await repo.list_for_org(org_id) if org_id is not None else await repo.list_all()
    return [AuditLogOut.model_validate(e) for e in entries]
