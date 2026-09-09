from datetime import datetime, timedelta

from fastapi import Response

import main as api_main
from jobs import worker_loop
from worker_heartbeat_repository import (
    WORKER_HEARTBEAT_STALE_AFTER_SECONDS,
    get_worker_status,
    record_worker_heartbeat,
)


def test_worker_heartbeat_is_healthy_then_stale():
    now = datetime(2026, 1, 5, 18, 0)
    record_worker_heartbeat(now=now)

    assert get_worker_status(now=now + timedelta(seconds=1))["is_healthy"] is True
    stale_status = get_worker_status(
        now=now + timedelta(seconds=WORKER_HEARTBEAT_STALE_AFTER_SECONDS + 1)
    )
    assert stale_status["is_healthy"] is False
    assert stale_status["last_heartbeat_at"] == now


def test_worker_cycle_continues_metrics_after_disclosure_exception(monkeypatch):
    heartbeat_calls = []
    metric_calls = []

    monkeypatch.setattr(
        worker_loop,
        "record_heartbeat_safely",
        lambda **kwargs: heartbeat_calls.append(kwargs),
    )
    monkeypatch.setattr(
        worker_loop,
        "sync_disclosures",
        lambda: (_ for _ in ()).throw(RuntimeError("mock disclosure failure")),
    )
    monkeypatch.setattr(worker_loop, "should_sync_metrics", lambda *_: True)
    monkeypatch.setattr(worker_loop, "sync_metrics", lambda: metric_calls.append("ran"))

    assert worker_loop.run_cycle(None) is not None
    assert metric_calls == ["ran"]
    assert any("공시 수집" in call.get("error_summary", "") for call in heartbeat_calls)


def test_ready_api_uses_db_and_worker_heartbeat_without_collection_calls():
    now = datetime.now()
    record_worker_heartbeat(now=now, clear_error=True)

    response = Response()
    payload = api_main.ready_check(response)

    assert response.status_code == 200
    assert payload["ready"] is True
    assert payload["database"] == {"connected": True}
    assert payload["worker"]["last_heartbeat_at"] == now
    assert payload["collections"]["last_successful_disclosure_at"] is None
    assert payload["collections"]["last_successful_metric_at"] is None


def test_ready_api_returns_503_for_stale_worker_heartbeat():
    stale_at = datetime.now() - timedelta(
        seconds=WORKER_HEARTBEAT_STALE_AFTER_SECONDS + 1
    )
    record_worker_heartbeat(now=stale_at)

    response = Response()
    payload = api_main.ready_check(response)

    assert response.status_code == 503
    assert payload["ready"] is False
    assert payload["worker"]["is_healthy"] is False
