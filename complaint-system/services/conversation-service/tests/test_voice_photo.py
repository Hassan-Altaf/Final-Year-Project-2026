"""Voice + photo validation/verdict (no API key needed — graceful paths)."""

import asyncio

import pytest

from conversation_service.services import photo, voice
from cs_common.errors import ServiceUnavailableError, ValidationAppError

# Smallest valid 1x1 PNG.
_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
    b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00"
    b"\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_voice_validation_and_disabled() -> None:
    with pytest.raises(ValidationAppError):
        asyncio.run(voice.transcribe(b"", "a.webm", "audio/webm"))  # empty
    # No GROQ_API_KEY in tests -> voice disabled (after passing size validation).
    with pytest.raises(ServiceUnavailableError):
        asyncio.run(voice.transcribe(b"x" * 100, "a.webm", "audio/webm"))


def test_photo_validation() -> None:
    with pytest.raises(ValidationAppError):
        photo.store_photo("s1", b"", "image/png")  # empty
    with pytest.raises(ValidationAppError):
        photo.store_photo("s1", b"data", "application/pdf")  # wrong type


def test_photo_store_and_unverified(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(photo.settings, "photo_dir_override", str(tmp_path))
    photo.store_photo("sess1", _PNG, "image/png")
    written = list(tmp_path.glob("*.png"))
    assert len(written) == 1 and written[0].stat().st_size > 0

    # No API key -> verdict is "unverified" (verified is None), never raises.
    verdict = asyncio.run(photo.verify_photo(_PNG, "image/png", "Gas Leakage"))
    assert verdict["verified"] is None
