"""Provider channel selection, mock-mode degradation, and retry/backoff."""

import asyncio

from notification_service.services import providers


def _clear_keys(monkeypatch) -> None:
    for attr in ("twilio_account_sid", "twilio_auth_token", "twilio_from_number",
                 "sendgrid_api_key", "sendgrid_from_email"):
        monkeypatch.setattr(providers.settings, attr, "")


def test_mock_mode_when_no_keys(monkeypatch) -> None:
    _clear_keys(monkeypatch)
    assert providers.settings.sms_enabled is False
    assert providers.settings.email_enabled is False
    status, attempts, error = asyncio.run(providers.send_sms("03001234567", "hello"))
    assert status == "mock" and attempts == 0 and error is None
    status, attempts, error = asyncio.run(providers.send_email("a@b.com", "subj", "body"))
    assert status == "mock"


def test_send_dispatches_by_channel(monkeypatch) -> None:
    _clear_keys(monkeypatch)
    assert asyncio.run(providers.send("sms", "0300", "s", "b"))[0] == "mock"
    assert asyncio.run(providers.send("email", "a@b.com", "s", "b"))[0] == "mock"


def test_classify() -> None:
    assert providers._classify(200) == (True, False)
    assert providers._classify(202) == (True, False)
    assert providers._classify(400) == (False, True)   # permanent
    assert providers._classify(429) == (False, False)  # transient (rate limited)
    assert providers._classify(503) == (False, False)  # transient


async def _no_sleep(*_a, **_k) -> None:
    return None


def test_retry_succeeds_after_transient_failures(monkeypatch) -> None:
    monkeypatch.setattr(providers.asyncio, "sleep", _no_sleep)
    calls = {"n": 0}

    async def once():
        calls["n"] += 1
        if calls["n"] < 3:
            return False, False, "boom"  # transient
        return True, False, None

    status, attempts, error = asyncio.run(providers._with_retry(once, max_attempts=3))
    assert status == "sent" and attempts == 3 and error is None


def test_retry_stops_on_permanent_failure(monkeypatch) -> None:
    monkeypatch.setattr(providers.asyncio, "sleep", _no_sleep)
    calls = {"n": 0}

    async def once():
        calls["n"] += 1
        return False, True, "bad number"  # permanent → no retry

    status, attempts, error = asyncio.run(providers._with_retry(once, max_attempts=3))
    assert status == "failed" and attempts == 1 and calls["n"] == 1


def test_retry_exhausts_attempts(monkeypatch) -> None:
    monkeypatch.setattr(providers.asyncio, "sleep", _no_sleep)

    async def once():
        return False, False, "still failing"

    status, attempts, _error = asyncio.run(providers._with_retry(once, max_attempts=3))
    assert status == "failed" and attempts == 3
