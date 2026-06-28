"""SLA escalation scan: escalates breached complaints, counts only real escalations."""

import asyncio

from notification_service.services import scheduler


def _aio(value):
    async def coro():
        return value
    return coro()


def test_run_once_escalates_each_overdue(monkeypatch) -> None:
    escalated_ids: list[str] = []

    monkeypatch.setattr(
        scheduler.clients, "list_overdue",
        lambda: _aio([{"complaint_id": "A"}, {"complaint_id": "B"}]),
    )

    async def fake_escalate(cid):
        escalated_ids.append(cid)
        return {"complaint_id": cid, "escalated": True, "status": "Escalated"}

    monkeypatch.setattr(scheduler.clients, "escalate", fake_escalate)

    count = asyncio.run(scheduler.run_once())
    assert count == 2 and escalated_ids == ["A", "B"]


def test_run_once_ignores_already_escalated(monkeypatch) -> None:
    # complaint-service returns escalated=False when it was a no-op (idempotent).
    monkeypatch.setattr(scheduler.clients, "list_overdue", lambda: _aio([{"complaint_id": "A"}]))
    monkeypatch.setattr(
        scheduler.clients, "escalate",
        lambda cid: _aio({"complaint_id": cid, "escalated": False, "status": "Escalated"}),
    )
    assert asyncio.run(scheduler.run_once()) == 0


def test_run_once_empty_when_nothing_overdue(monkeypatch) -> None:
    monkeypatch.setattr(scheduler.clients, "list_overdue", lambda: _aio([]))
    assert asyncio.run(scheduler.run_once()) == 0
