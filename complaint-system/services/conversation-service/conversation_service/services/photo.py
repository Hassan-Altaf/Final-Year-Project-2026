"""Optional photo evidence: validate, store, and AI-verify relevance (FR-12).

If the vision model is unavailable (no key / error), the photo is accepted and
flagged 'unverified' — verification never blocks complaint submission.
"""

from __future__ import annotations

import base64
import json
import logging
import re
from pathlib import Path
from uuid import uuid4

from cs_common.config import find_repo_root
from cs_common.errors import ValidationAppError

from ..config import SERVICE_DIR, get_settings

logger = logging.getLogger("cs.conversation.photo")
settings = get_settings()

_ALLOWED = {"image/jpeg": "jpg", "image/jpg": "jpg", "image/png": "png"}
_REPO_ROOT = find_repo_root(SERVICE_DIR)


def _validate(data: bytes, content_type: str | None) -> str:
    if not data:
        raise ValidationAppError("The photo file is empty.")
    if len(data) > settings.max_photo_mb * 1024 * 1024:
        raise ValidationAppError(f"Photo exceeds the {settings.max_photo_mb} MB limit.")
    ext = _ALLOWED.get((content_type or "").lower())
    if ext is None:
        raise ValidationAppError("Only JPEG or PNG photos are accepted.")
    return ext


def store_photo(session_id: str, data: bytes, content_type: str | None) -> str:
    """Persist the photo and return a repo-relative path string."""
    ext = _validate(data, content_type)
    settings.photo_dir.mkdir(parents=True, exist_ok=True)
    path = settings.photo_dir / f"{session_id}_{uuid4().hex[:8]}.{ext}"
    path.write_bytes(data)
    try:
        return path.relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


async def verify_photo(data: bytes, content_type: str | None, complaint_label: str) -> dict:
    """Return {verified: bool|None, confidence: float, reason: str}. Never raises."""
    if not settings.groq_api_key:
        return {"verified": None, "confidence": 0.0, "reason": "Vision check not enabled — stored unverified."}
    try:
        from groq import AsyncGroq

        b64 = base64.b64encode(data).decode("ascii")
        mime = (content_type or "image/jpeg").lower()
        data_url = f"data:{mime};base64,{b64}"
        prompt = (
            f"You verify complaint photo evidence. The complaint type is: \"{complaint_label}\".\n"
            "Does this image plausibly show evidence relevant to that complaint type?\n"
            'Reply ONLY as compact JSON: {"relevant": true|false, "confidence": 0.0-1.0, "reason": "short"}.'
        )
        client = AsyncGroq(api_key=settings.groq_api_key)
        resp = await client.chat.completions.create(
            model=settings.groq_vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }],
            temperature=0,
            max_tokens=120,
        )
        content = resp.choices[0].message.content or ""
        match = re.search(r"\{.*\}", content, re.DOTALL)
        parsed = json.loads(match.group(0)) if match else {}
        return {
            "verified": bool(parsed.get("relevant", False)),
            "confidence": float(parsed.get("confidence", 0.0)),
            "reason": str(parsed.get("reason", ""))[:200],
        }
    except Exception as exc:  # noqa: BLE001 - never block submission
        logger.warning("photo_verify_failed error=%s", exc)
        return {"verified": None, "confidence": 0.0, "reason": "Verification unavailable — stored unverified."}
