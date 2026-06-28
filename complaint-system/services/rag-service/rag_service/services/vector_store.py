"""Per-organization FAISS index: build, persist, load (cached) and search.

Each org has an `IndexFlatIP` over L2-normalized vectors (so inner product is
cosine similarity), persisted to `<data_dir>/org_<id>.index` with a sidecar
`org_<id>.ids.json` mapping vector position -> chunk id.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..config import RagSettings, get_settings

logger = logging.getLogger("cs.rag.vectorstore")


class VectorStore:
    def __init__(self, data_dir: Path, dimension: int) -> None:
        self.dir = Path(data_dir)
        self.dimension = dimension
        self.dir.mkdir(parents=True, exist_ok=True)
        # org_id -> (faiss index, ids list)
        self._cache: dict[int, tuple[object, list[int]]] = {}

    def _index_path(self, org_id: int) -> Path:
        return self.dir / f"org_{org_id}.index"

    def _ids_path(self, org_id: int) -> Path:
        return self.dir / f"org_{org_id}.ids.json"

    def build(self, org_id: int, vectors: np.ndarray, chunk_ids: list[int]) -> None:
        import faiss

        self._cache.pop(org_id, None)
        if not chunk_ids:
            self.delete(org_id)
            return
        index = faiss.IndexFlatIP(self.dimension)
        index.add(vectors.astype("float32"))
        faiss.write_index(index, str(self._index_path(org_id)))
        self._ids_path(org_id).write_text(json.dumps(chunk_ids), encoding="utf-8")
        logger.info("index_built org_id=%s vectors=%s", org_id, len(chunk_ids))

    def _load(self, org_id: int):
        if org_id in self._cache:
            return self._cache[org_id]
        index_path, ids_path = self._index_path(org_id), self._ids_path(org_id)
        if not index_path.exists() or not ids_path.exists():
            return None
        import faiss

        index = faiss.read_index(str(index_path))
        ids = json.loads(ids_path.read_text(encoding="utf-8"))
        self._cache[org_id] = (index, ids)
        return self._cache[org_id]

    def search(self, org_id: int, query_vector: np.ndarray, k: int) -> list[tuple[int, float]]:
        loaded = self._load(org_id)
        if loaded is None:
            return []
        index, ids = loaded
        total = index.ntotal  # type: ignore[attr-defined]
        if total == 0:
            return []
        k = min(k, total)
        scores, positions = index.search(query_vector.astype("float32").reshape(1, -1), k)  # type: ignore[attr-defined]
        hits: list[tuple[int, float]] = []
        for score, pos in zip(scores[0], positions[0]):
            if 0 <= pos < len(ids):
                hits.append((ids[pos], float(score)))
        return hits

    def delete(self, org_id: int) -> None:
        self._cache.pop(org_id, None)
        for path in (self._index_path(org_id), self._ids_path(org_id)):
            if path.exists():
                path.unlink()

    def vector_count(self, org_id: int) -> int:
        loaded = self._load(org_id)
        return int(loaded[0].ntotal) if loaded else 0  # type: ignore[attr-defined]


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    settings: RagSettings = get_settings()
    return VectorStore(settings.data_dir, settings.rag_embedding_dim)
