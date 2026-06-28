"""Text embedding with a pluggable backend.

Backends (selected by RAG_EMBEDDING_BACKEND):
  - "fastembed": all-MiniLM-L6-v2 (384-d) served locally via ONNX. The model is
    downloaded once on first use. This is the production/default backend.
  - "hash": deterministic, dependency-free feature hashing. Used by tests/CI so
    they need no model download. Captures lexical overlap, not deep semantics.

All vectors are L2-normalized so FAISS inner-product == cosine similarity.
"""

from __future__ import annotations

import hashlib
import logging
import re
from functools import lru_cache
from typing import Protocol

import numpy as np

from ..config import RagSettings, get_settings

logger = logging.getLogger("cs.rag.embedding")

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _normalize(matrix: np.ndarray) -> np.ndarray:
    matrix = matrix.astype("float32")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


class EmbeddingModel(Protocol):
    dimension: int

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


class HashingEmbedder:
    """Deterministic feature-hashing embedder (no external deps / downloads)."""

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def _embed_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dimension, dtype="float32")
        for token in _TOKEN_RE.findall(text.lower()):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] & 1 else -1.0
            vec[bucket] += sign
        return vec

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype="float32")
        return _normalize(np.vstack([self._embed_one(t) for t in texts]))

    def embed_query(self, text: str) -> np.ndarray:
        return _normalize(self._embed_one(text).reshape(1, -1))[0]


class FastEmbedEmbedder:
    """all-MiniLM-L6-v2 embeddings via fastembed (ONNX). Model loads lazily."""

    def __init__(self, model_name: str, dimension: int = 384) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self._model = None

    @property
    def model(self):
        if self._model is None:
            try:
                from fastembed import TextEmbedding
            except ImportError as exc:  # pragma: no cover
                raise RuntimeError(
                    "fastembed is not installed. Install it, or set "
                    "RAG_EMBEDDING_BACKEND=hash."
                ) from exc
            logger.info("loading_embedding_model model=%s", self.model_name)
            self._model = TextEmbedding(model_name=self.model_name)
        return self._model

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimension), dtype="float32")
        vectors = np.array(list(self.model.embed(texts)), dtype="float32")
        return _normalize(vectors)

    def embed_query(self, text: str) -> np.ndarray:
        vectors = np.array(list(self.model.query_embed([text])), dtype="float32")
        return _normalize(vectors)[0]


def _build(settings: RagSettings) -> EmbeddingModel:
    backend = settings.rag_embedding_backend.lower()
    if backend == "hash":
        return HashingEmbedder(settings.rag_embedding_dim)
    if backend == "fastembed":
        return FastEmbedEmbedder(settings.rag_embedding_model, settings.rag_embedding_dim)
    raise ValueError(f"Unknown RAG_EMBEDDING_BACKEND: {settings.rag_embedding_backend}")


@lru_cache(maxsize=1)
def get_embedder() -> EmbeddingModel:
    """Process-wide singleton embedder."""
    return _build(get_settings())
