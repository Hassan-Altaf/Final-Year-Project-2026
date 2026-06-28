"""Split document text into overlapping, paragraph-aware chunks for embedding."""

from __future__ import annotations

import re

_PARAGRAPH_RE = re.compile(r"\n\s*\n")


def _split_long(paragraph: str, size: int, overlap: int) -> list[str]:
    """Hard-split an oversized paragraph into windows with overlap."""
    step = max(size - overlap, 1)
    return [paragraph[i : i + size] for i in range(0, len(paragraph), step)]


def chunk_text(text: str, size: int = 800, overlap: int = 120) -> list[str]:
    """Group paragraphs into ~`size`-char chunks; hard-split anything too large."""
    text = (text or "").strip()
    if not text:
        return []

    chunks: list[str] = []
    current = ""
    for raw in _PARAGRAPH_RE.split(text):
        paragraph = raw.strip()
        if not paragraph:
            continue
        if len(paragraph) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_long(paragraph, size, overlap))
            continue
        if not current:
            current = paragraph
        elif len(current) + len(paragraph) + 1 <= size:
            current = f"{current}\n{paragraph}"
        else:
            chunks.append(current)
            current = paragraph

    if current:
        chunks.append(current)
    return [c.strip() for c in chunks if c.strip()]
