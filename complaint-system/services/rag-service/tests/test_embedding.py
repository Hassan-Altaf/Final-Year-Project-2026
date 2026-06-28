import numpy as np

from rag_service.services.embedding import HashingEmbedder


def test_hashing_embedder_shape_and_norm() -> None:
    emb = HashingEmbedder(dimension=384)
    vectors = emb.embed_documents(["water leakage complaint", "high electricity bill"])
    assert vectors.shape == (2, 384)
    # L2-normalized → unit vectors.
    norms = np.linalg.norm(vectors, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)


def test_hashing_embedder_is_deterministic() -> None:
    emb = HashingEmbedder()
    a = emb.embed_query("gas leak emergency")
    b = emb.embed_query("gas leak emergency")
    assert np.allclose(a, b)


def test_lexical_similarity_ranks_related_higher() -> None:
    emb = HashingEmbedder()
    query = emb.embed_query("water supply problem in my area")
    related = emb.embed_query("there is a water supply problem")
    unrelated = emb.embed_query("electricity meter reading dispute")
    assert float(query @ related) > float(query @ unrelated)
