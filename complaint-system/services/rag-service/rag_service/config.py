"""RAG Service settings (extends the shared base with RAG-specific fields)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from cs_common.config import BaseServiceSettings, find_repo_root, load_settings
from cs_common.constants import SERVICES

SERVICE_NAME = "rag-service"
SERVICE_DIR = Path(__file__).resolve().parents[1]


class RagSettings(BaseServiceSettings):
    # Where FAISS indexes are persisted (empty → <repo>/data/rag).
    rag_data_dir: str = ""

    # Embedding backend: "fastembed" (all-MiniLM-L6-v2 via ONNX) or "hash" (tests).
    rag_embedding_backend: str = "fastembed"
    rag_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_embedding_dim: int = 384

    # Chunking + retrieval defaults.
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_top_k: int = 5
    rag_max_upload_mb: int = 10
    # Redis cache TTL (seconds) for hot retrievals.
    rag_cache_ttl: int = 300

    @property
    def data_dir(self) -> Path:
        if self.rag_data_dir:
            return Path(self.rag_data_dir)
        return find_repo_root(SERVICE_DIR) / "data" / "rag"


@lru_cache
def get_settings() -> RagSettings:
    return load_settings(SERVICE_NAME, SERVICE_DIR, SERVICES[SERVICE_NAME].port, RagSettings)
