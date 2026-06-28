"""Structured retrieval: embed query → FAISS search → return matched complaint
types with their full field schema + supporting context chunks. Cached in Redis.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..config import get_settings
from ..repositories.chunk_repo import ChunkRepository
from ..schemas.retrieval import ComplaintTypeMatch, ContextChunk, RetrieveResponse
from . import cache
from .embedding import get_embedder
from .vector_store import get_vector_store


async def retrieve(
    session: AsyncSession, *, org_id: int, query: str, complaint_type: str | None, top_k: int
) -> RetrieveResponse:
    settings = get_settings()
    key = cache.make_key(org_id, query, complaint_type)

    cached = await cache.get_cached(settings.redis_url, key)
    if cached is not None:
        return RetrieveResponse(**cached)

    embedder = get_embedder()
    store = get_vector_store()
    repo = ChunkRepository(session)

    query_vector = await run_in_threadpool(embedder.embed_query, query)
    hits = await run_in_threadpool(store.search, org_id, query_vector, top_k)

    entries = {e.id: e for e in await repo.get_by_ids([cid for cid, _ in hits])} if hits else {}

    matches: list[ComplaintTypeMatch] = []
    context: list[ContextChunk] = []
    seen: set[str] = set()
    for chunk_id, score in hits:
        entry = entries.get(chunk_id)
        if entry is None or not entry.field_schema:
            continue
        context.append(
            ContextChunk(complaint_type=entry.complaint_type or "", content=entry.content, score=round(score, 4))
        )
        if entry.complaint_type and entry.complaint_type not in seen:
            seen.add(entry.complaint_type)
            matches.append(ComplaintTypeMatch(**entry.field_schema, score=round(score, 4)))

    # If a specific complaint_type was requested, ensure it is present and first.
    if complaint_type:
        matches = [m for m in matches if m.complaint_type != complaint_type]
        explicit = await repo.get_by_type(org_id, complaint_type)
        if explicit is not None and explicit.field_schema:
            matches.insert(0, ComplaintTypeMatch(**explicit.field_schema, score=1.0))

    response = RetrieveResponse(org_id=org_id, query=query, matches=matches, context_chunks=context)
    await cache.set_cached(settings.redis_url, key, response.model_dump(), settings.rag_cache_ttl)
    return response
