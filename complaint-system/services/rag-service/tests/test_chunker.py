from rag_service.services.chunker import chunk_text


def test_empty_text_yields_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_is_single_chunk() -> None:
    chunks = chunk_text("A short complaint rule.", size=800)
    assert chunks == ["A short complaint rule."]


def test_paragraphs_group_under_size() -> None:
    text = "Para one.\n\nPara two.\n\nPara three."
    chunks = chunk_text(text, size=800)
    assert len(chunks) == 1
    assert "Para one." in chunks[0] and "Para three." in chunks[0]


def test_long_paragraph_is_split_with_overlap() -> None:
    text = "x" * 2000
    chunks = chunk_text(text, size=800, overlap=100)
    assert len(chunks) >= 3
    assert all(len(c) <= 800 for c in chunks)
