"""RAG Service entry point.

Run locally:  uvicorn rag_service.main:app --app-dir services/rag-service --port 8002
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from cs_common.app import create_app

from .api.documents_router import router as documents_router
from .api.retrieval_router import router as retrieval_router
from .config import get_settings
from .core.db import dispose_engine
from .services.embedding import get_embedder

settings = get_settings()
logger = logging.getLogger("cs.rag")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Ensure the FAISS data directory exists on startup.
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    # Warm the embedding model so the first retrieval isn't slowed by a cold load.
    try:
        await run_in_threadpool(get_embedder().embed_query, "warmup")
        logger.info("embedding_model_warmed backend=%s", settings.rag_embedding_backend)
    except Exception as exc:  # noqa: BLE001 - warmup is best-effort
        logger.warning("embedding_warmup_failed: %s", exc)
    yield
    await dispose_engine()


app = create_app(
    settings,
    title="RAG Service",
    routers=[documents_router, retrieval_router],
    lifespan=lifespan,
)
