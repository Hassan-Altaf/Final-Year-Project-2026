"""Dispatcher: recipient/channel selection, idempotent dedupe, persistence.

Uses a fake AsyncSession (the real NotificationRepository runs against it) and
mock providers/clients — no DB or network.
"""

import asyncio

import pytest

from notification_service.services import dispatcher


class FakeSession:
    def __init__(self, processed: bool = False) -> None:
        self.added: list = []
        self._processed = processed

    async def scalar(self, _stmt):
        return 1 if self._processed else 0

    def add(self, obj) -> None:
        self.added.append(obj)

    async def commit(self) -> None: ...


@pytest.fixture(autouse=True)
def _mock_io(monkeypatch):
    async def fake_send(channel, recipient, subject, body):
        return "mock", 0, None

    monkeypatch.setattr(dispatcher.providers, "send", fake_send)
    monkeypatch.setattr(dispatcher.clients, "get_subscribers", lambda *_a, **_k: _aio([]))
    monkeypatch.setattr(dispatcher.clients, "get_officers", lambda *_a, **_k: _aio([]))


def _aio(value):
    async def coro():
        return value
    return coro()


def _created(**over):
    base = {"event": "complaint.created", "event_id": "evt-1", "complaint_id": "WASA-2026-00001",
            "org_id": 1, "priority": "High", "type_label": "Water Leak", "language": "en",
            "citizen": {"name": "A", "phone": "03001234567", "email": "a@b.com"}}
    base.update(over)
    return base


def test_created_sends_sms_and_email() -> None:
    s = FakeSession()
    result = asyncio.run(dispatcher.handle_event(s, _created()))
    assert result["notifications"] == 2
    channels = {n.channel for n in s.added}
    assert channels == {"sms", "email"}
    assert all(n.status == "mock" and n.event_type == "complaint.created" for n in s.added)


def test_created_sms_only_when_no_email() -> None:
    s = FakeSession()
    payload = _created(citizen={"name": "A", "phone": "03001234567", "email": None})
    asyncio.run(dispatcher.handle_event(s, payload))
    assert [n.channel for n in s.added] == ["sms"]


def test_duplicate_event_is_skipped() -> None:
    s = FakeSession(processed=True)
    result = asyncio.run(dispatcher.handle_event(s, _created()))
    assert result["skipped"] is True and not s.added


def test_missing_event_id_skipped() -> None:
    s = FakeSession()
    result = asyncio.run(dispatcher.handle_event(s, {"event": "complaint.created"}))
    assert result["skipped"] is True


def test_status_changed_notifies_citizen_and_subscribers(monkeypatch) -> None:
    monkeypatch.setattr(
        dispatcher.clients, "get_subscribers",
        lambda *_a, **_k: _aio([{"phone": "03009998877", "name": "Sub"}]),
    )
    s = FakeSession()
    payload = _created(event="complaint.status_changed", event_id="evt-2", to_status="Assigned")
    asyncio.run(dispatcher.handle_event(s, payload))
    # citizen sms + citizen email + 1 subscriber sms = 3
    assert len(s.added) == 3
    assert "03009998877" in {n.recipient for n in s.added}


def test_escalated_notifies_citizen_and_officers(monkeypatch) -> None:
    monkeypatch.setattr(
        dispatcher.clients, "get_officers",
        lambda *_a, **_k: _aio([{"email": "officer@cms.gov.pk", "role": "AUTHORITY_OFFICER"}]),
    )
    s = FakeSession()
    payload = _created(event="complaint.escalated", event_id="evt-3", to_status="Escalated",
                       citizen={"name": "A", "phone": "03001234567", "email": None})
    asyncio.run(dispatcher.handle_event(s, payload))
    recipients = {n.recipient for n in s.added}
    assert "03001234567" in recipients and "officer@cms.gov.pk" in recipients


def test_cluster_notifies_officers_only(monkeypatch) -> None:
    monkeypatch.setattr(
        dispatcher.clients, "get_officers",
        lambda *_a, **_k: _aio([{"email": "o1@cms.gov.pk"}, {"email": "o2@cms.gov.pk"}]),
    )
    s = FakeSession()
    payload = {"event": "cluster.detected", "event_id": "evt-4", "org_id": 1, "complaint_count": 3}
    asyncio.run(dispatcher.handle_event(s, payload))
    assert len(s.added) == 2 and all(n.channel == "email" for n in s.added)
