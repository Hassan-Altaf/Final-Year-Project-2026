"""Extract plain text from an uploaded knowledge document (text/markdown/PDF)."""

from __future__ import annotations

import io

from cs_common.errors import ValidationAppError


def extract_text(filename: str | None, content_type: str | None, data: bytes) -> str:
    name = (filename or "").lower()
    ctype = (content_type or "").lower()

    if name.endswith(".pdf") or "pdf" in ctype:
        return _extract_pdf(data)

    # Treat everything else as UTF-8 text (txt, md, csv, ...).
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", errors="ignore")


def _extract_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise ValidationAppError("PDF support is not available on the server.") from exc
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as exc:  # noqa: BLE001
        raise ValidationAppError("Could not read the PDF file.") from exc
