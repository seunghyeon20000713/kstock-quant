from contextlib import contextmanager
from datetime import date

import httpx
import pytest

import dart_client
import main as api_main
from database import SessionLocal
from disclosure_repository import (
    get_saved_disclosures_by_stock_code,
    save_disclosures_and_update_state,
)
from jobs import sync_disclosures
from models import Disclosure, DisclosureSyncRun, DisclosureSyncState


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self) -> dict:
        return self.payload


def disclosure(receipt_no: str, received_at: str = "20260102") -> dict:
    return {
        "corp_name": "테스트회사",
        "stock_code": "005930",
        "rcept_no": receipt_no,
        "report_nm": f"테스트 공시 {receipt_no}",
        "rcept_dt": received_at,
    }


def test_disclosure_pagination_retries_without_external_requests(monkeypatch):
    calls: list[int] = []
    sleeps: list[int] = []

    def fake_get(url, params, timeout):
        calls.append(params["page_no"])
        if len(calls) == 1:
            raise httpx.ConnectError("mock connection failure")
        if params["page_no"] == 1:
            return FakeResponse(
                {"status": "000", "total_page": "2", "list": [disclosure("1")]}
            )
        return FakeResponse(
            {"status": "000", "total_page": "2", "list": [disclosure("2")]}
        )

    monkeypatch.setattr(dart_client.httpx, "get", fake_get)
    monkeypatch.setattr(dart_client.time, "sleep", sleeps.append)

    items = dart_client.get_disclosures_since(
        dart_client.date(2026, 1, 1),
        dart_client.date(2026, 1, 2),
    )

    assert [item["rcept_no"] for item in items] == ["1", "2"]
    assert calls == [1, 1, 2]
    assert sleeps == [1]


def test_worker_uses_cursor_and_skips_already_saved_disclosures(monkeypatch):
    fetched_items = [disclosure("202601020001"), disclosure("202601020002")]
    requested_start_dates = []

    def fake_get_disclosures_since(start_date):
        requested_start_dates.append(start_date)
        return fetched_items

    monkeypatch.setattr(sync_disclosures, "get_disclosures_since", fake_get_disclosures_since)

    assert sync_disclosures.main() == 2
    assert sync_disclosures.main() == 0

    db = SessionLocal()
    try:
        assert db.query(Disclosure).count() == 2
        state = db.get(DisclosureSyncState, "opendart")
        assert state is not None
        assert state.last_receipt_no == "202601020002"
        assert len(requested_start_dates) == 2
        assert requested_start_dates[1] == state.last_received_at
    finally:
        db.close()


def test_worker_failure_preserves_existing_data_and_state(monkeypatch, caplog):
    save_disclosures_and_update_state(
        [
            {
                "company": "기존회사",
                "stock_code": "005930",
                "receipt_no": "202601010001",
                "report_name": "기존 공시",
                "received_at": "20260101",
            }
        ]
    )
    monkeypatch.setattr(
        sync_disclosures,
        "get_disclosures_since",
        lambda start_date: (_ for _ in ()).throw(RuntimeError("mock OpenDART failure")),
    )

    with pytest.raises(RuntimeError, match="mock OpenDART failure"):
        sync_disclosures.main()

    db = SessionLocal()
    try:
        assert db.query(Disclosure).count() == 1
        assert db.get(DisclosureSyncState, "opendart").last_receipt_no == "202601010001"
        failed_run = db.query(DisclosureSyncRun).filter_by(status="failed").one()
        assert "mock OpenDART failure" in failed_run.error_summary
    finally:
        db.close()
    assert "기존 공시와 성공 수집 상태를 유지합니다" in caplog.text


def test_worker_skips_when_another_worker_holds_the_lock(monkeypatch):
    @contextmanager
    def unavailable_lock():
        yield False

    monkeypatch.setattr(sync_disclosures, "disclosure_sync_lock", unavailable_lock)
    monkeypatch.setattr(
        sync_disclosures,
        "get_disclosures_since",
        lambda start_date: pytest.fail("lock acquisition failure must skip network work"),
    )

    assert sync_disclosures.main() == 0


def test_disclosure_api_reads_stored_records_only(monkeypatch):
    stored = [{"company": "저장회사", "stock_code": "005930"}]
    monkeypatch.setattr(api_main, "get_saved_disclosures", lambda: stored)

    assert api_main.recent_disclosures() == {
        "total_count": 1,
        "disclosures": stored,
    }


def test_stock_disclosure_api_returns_at_most_ten_stored_records(monkeypatch):
    stored = [
        {
            "company": "저장회사",
            "stock_code": "005930",
            "report_name": "분기보고서",
            "received_at": "20260102",
            "receipt_no": "202601020001",
        }
    ]
    calls = []

    def get_stored(stock_code, limit):
        calls.append((stock_code, limit))
        return stored

    monkeypatch.setattr(api_main, "get_saved_disclosures_by_stock_code", get_stored)

    assert api_main.stock_disclosures("005930") == {
        "stock_code": "005930",
        "count": 1,
        "disclosures": stored,
    }
    assert calls == [("005930", 10)]


def test_stock_disclosure_repository_returns_latest_ten_for_requested_stock():
    db = SessionLocal()
    try:
        for index in range(1, 12):
            db.add(
                Disclosure(
                    company="저장회사",
                    stock_code="005930",
                    receipt_no=f"202601{index:02d}0001",
                    report_name=f"공시 {index}",
                    received_at=date(2026, 1, index),
                )
            )
        db.add(
            Disclosure(
                company="다른회사",
                stock_code="000660",
                receipt_no="202601120001",
                report_name="다른 종목 공시",
                received_at=date(2026, 1, 12),
            )
        )
        db.commit()
    finally:
        db.close()

    disclosures = get_saved_disclosures_by_stock_code("005930")

    assert len(disclosures) == 10
    assert disclosures[0]["received_at"] == "20260111"
    assert disclosures[-1]["received_at"] == "20260102"
    assert all(item["stock_code"] == "005930" for item in disclosures)
