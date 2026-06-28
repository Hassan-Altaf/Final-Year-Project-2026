"""Speech-to-text via Groq Whisper (FR-04). Disabled gracefully without an API key."""

from __future__ import annotations

import io
import logging

from cs_common.errors import ServiceUnavailableError, ValidationAppError

from ..config import get_settings

logger = logging.getLogger("cs.conversation.voice")
settings = get_settings()

_ALLOWED_AUDIO = ("audio/", "video/webm", "application/octet-stream")


def _validate(data: bytes, content_type: str | None) -> None:
    if not data:
        raise ValidationAppError("The audio recording is empty.")
    if len(data) > settings.max_audio_mb * 1024 * 1024:
        raise ValidationAppError(f"Audio exceeds the {settings.max_audio_mb} MB limit.")


async def transcribe(data: bytes, filename: str, content_type: str | None) -> str:
    """Transcribe audio to text. Raises ServiceUnavailableError if voice is disabled."""
    _validate(data, content_type)
    if not settings.voice_enabled:
        raise ServiceUnavailableError("Voice input is not enabled on this server (no API key).")
    try:
        from groq import AsyncGroq

        client = AsyncGroq(api_key=settings.groq_api_key)
        buffer = io.BytesIO(data)
        buffer.name = filename or "audio.webm"
        result = await client.audio.transcriptions.create(
            model=settings.groq_whisper_model, file=buffer
        )
        return (result.text or "").strip()
    except Exception as exc:  # noqa: BLE001
        logger.warning("transcription_failed error=%s", exc)
        raise ServiceUnavailableError("Could not transcribe the audio. Please type your message.") from exc
