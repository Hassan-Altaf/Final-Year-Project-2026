"""SMS (Twilio) + email (SendGrid) delivery over their REST APIs (no SDKs).

Graceful degradation:
  * No provider key for a channel  -> MOCK MODE: returns status 'mock' (the row is
    still persisted and the rendered message logged), so the whole flow is
    demonstrable with zero paid setup.
  * Transient failures (network / 5xx / 429) are retried with exponential backoff
    up to `notify_max_attempts`; permanent 4xx failures are not retried.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable

import httpx

from ..config import get_settings

logger = logging.getLogger("cs.notification.providers")
settings = get_settings()

# send_once returns (ok, permanent_failure, error_message).
SendOnce = Callable[[], Awaitable[tuple[bool, bool, str | None]]]


async def _with_retry(send_once: SendOnce, max_attempts: int) -> tuple[str, int, str | None]:
    """Run send_once with exponential backoff. Returns (status, attempts, error)."""
    attempt = 0
    last_error: str | None = None
    while attempt < max_attempts:
        attempt += 1
        try:
            ok, permanent, error = await send_once()
            if ok:
                return "sent", attempt, None
            last_error = error
            if permanent:
                return "failed", attempt, error
        except Exception as exc:  # noqa: BLE001 - any transport error is transient
            last_error = str(exc)
        if attempt < max_attempts:
            await asyncio.sleep(min(0.2 * (2 ** (attempt - 1)), 2.0))
    return "failed", attempt, last_error


def _classify(status_code: int) -> tuple[bool, bool]:
    """(ok, permanent). 2xx ok; 4xx (except 429) permanent; else transient."""
    if 200 <= status_code < 300:
        return True, False
    if 400 <= status_code < 500 and status_code != 429:
        return False, True
    return False, False


async def send_sms(recipient: str, body: str) -> tuple[str, int, str | None]:
    if not settings.sms_enabled:
        logger.info("MOCK SMS to %s: %s", recipient, body)
        return "mock", 0, None

    async def once() -> tuple[bool, bool, str | None]:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json"
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                url,
                data={"To": recipient, "From": settings.twilio_from_number, "Body": body},
                auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            )
        ok, permanent = _classify(resp.status_code)
        return ok, permanent, None if ok else f"twilio {resp.status_code}: {resp.text[:200]}"

    return await _with_retry(once, settings.notify_max_attempts)


async def send_email(recipient: str, subject: str, body: str) -> tuple[str, int, str | None]:
    if not settings.email_enabled:
        logger.info("MOCK EMAIL to %s | %s | %s", recipient, subject, body)
        return "mock", 0, None

    async def once() -> tuple[bool, bool, str | None]:
        payload = {
            "personalizations": [{"to": [{"email": recipient}]}],
            "from": {"email": settings.sendgrid_from_email},
            "subject": subject,
            "content": [{"type": "text/plain", "value": body}],
        }
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://api.sendgrid.com/v3/mail/send",
                json=payload,
                headers={"Authorization": f"Bearer {settings.sendgrid_api_key}"},
            )
        ok, permanent = _classify(resp.status_code)
        return ok, permanent, None if ok else f"sendgrid {resp.status_code}: {resp.text[:200]}"

    return await _with_retry(once, settings.notify_max_attempts)


async def send(channel: str, recipient: str, subject: str, body: str) -> tuple[str, int, str | None]:
    if channel == "sms":
        return await send_sms(recipient, body)
    return await send_email(recipient, subject, body)
