"""Structured-KB ingestion and FAISS (re)indexing.

A KB document is parsed into one entry per complaint type (each storing its full
structured field schema). Embeddings/FAISS run in a worker thread. The whole org
index is rebuilt on any change. Bad documents are recorded as FAILED, never crash.
Every change is written to the audit log (FR-30).
"""

from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from cs_common.errors import NotFoundError

from ..models.chunk import KbChunk
from ..models.document import KbDocument
from ..repositories.audit_repo import AuditRepository
from ..repositories.chunk_repo import ChunkRepository
from ..repositories.document_repo import DocumentRepository
from .embedding import get_embedder
from .extractor import extract_text
from .kb_parser import build_schema, parse_kb, searchable_text
from .vector_store import get_vector_store

logger = logging.getLogger("cs.rag.indexing")


async def reindex_org(session: AsyncSession, org_id: int) -> int:
    """Rebuild the org's FAISS index from its persisted entries. Returns #vectors."""
    entries = await ChunkRepository(session).list_by_org(org_id)
    store = get_vector_store()
    if not entries:
        store.delete(org_id)
        return 0
    embedder = get_embedder()
    vectors = await run_in_threadpool(embedder.embed_documents, [e.content for e in entries])
    await run_in_threadpool(store.build, org_id, vectors, [e.id for e in entries])
    return len(entries)


async def add_document(
    session: AsyncSession,
    *,
    org_id: int,
    title: str,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> KbDocument:
    repo = DocumentRepository(session)
    try:
        text = extract_text(filename, content_type, data)
        _org, _domain, types = parse_kb(text)

        document = KbDocument(
            org_id=org_id,
            title=title,
            source_filename=filename,
            content_type=content_type,
            char_count=len(text),
            chunk_count=len(types),
            status="PENDING",
        )
        await repo.add(document)
        await ChunkRepository(session).add_many(
            [
                KbChunk(
                    document_id=document.id,
                    org_id=org_id,
                    ordinal=i,
                    complaint_type=t.complaint_type,
                    content=searchable_text(t),
                    field_schema=build_schema(t),
                )
                for i, t in enumerate(types)
            ]
        )
        await reindex_org(session, org_id)  # reads the flushed entries
        document.status = "INDEXED"
        await session.commit()
        detail = f"{filename}: INDEXED, {len(types)} complaint types"
    except Exception as exc:  # noqa: BLE001 - bad docs become FAILED, never crash
        await session.rollback()
        logger.exception("kb_ingest_failed org_id=%s", org_id)
        document = KbDocument(
            org_id=org_id,
            title=title,
            source_filename=filename,
            content_type=content_type,
            char_count=len(data),
            chunk_count=0,
            status="FAILED",
            error=str(exc)[:500],
        )
        await repo.add(document)
        await session.commit()
        detail = f"{filename}: FAILED ({str(exc)[:120]})"

    await AuditRepository(session).add(
        org_id=org_id, action="UPLOAD", document_id=document.id,
        actor_id=actor_id, actor_role=actor_role, detail=detail,
    )
    await session.commit()
    return document


async def delete_document(
    session: AsyncSession, document_id: int, *, actor_id: int | None = None, actor_role: str | None = None
) -> int:
    repo = DocumentRepository(session)
    document = await repo.get_by_id(document_id)
    if document is None:
        raise NotFoundError("Document not found.")
    org_id = document.org_id
    filename = document.source_filename
    await repo.delete(document)
    await session.commit()
    await reindex_org(session, org_id)
    await AuditRepository(session).add(
        org_id=org_id, action="DELETE", document_id=document_id,
        actor_id=actor_id, actor_role=actor_role, detail=f"{filename} deleted",
    )
    await session.commit()
    return org_id


async def force_reindex(
    session: AsyncSession, org_id: int, *, actor_id: int | None = None, actor_role: str | None = None
) -> int:
    count = await reindex_org(session, org_id)
    await AuditRepository(session).add(
        org_id=org_id, action="REINDEX", document_id=None,
        actor_id=actor_id, actor_role=actor_role, detail=f"reindexed {count} entries",
    )
    await session.commit()
    return count
