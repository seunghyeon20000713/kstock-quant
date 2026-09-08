from datetime import date

import pytest
import requests

import market_client


class FakeResponse:
    def __init__(self, rows):
        self.rows = rows

    def raise_for_status(self):
        return None

    def json(self):
        return {"OutBlock_1": self.rows}


def test_market_rows_retries_empty_response_then_succeeds(monkeypatch):
    responses = [FakeResponse([]), FakeResponse([{"ISU_CD": "005930"}])]
    sleeps = []

    monkeypatch.setattr(market_client, "get_krx_api_key", lambda: "test")
    monkeypatch.setattr(
        market_client.requests,
        "get",
        lambda *args, **kwargs: responses.pop(0),
    )
    monkeypatch.setattr(market_client.time, "sleep", sleeps.append)

    assert market_client.get_market_rows("20260102") == [{"ISU_CD": "005930"}]
    assert sleeps == [0.5]


def test_market_snapshot_search_skips_holiday_to_previous_trade_day(monkeypatch):
    snapshots_by_date = {
        "20260105": {},
        "20260104": {},
        "20260103": {"005930": {"closing_price": 100.0, "listed_shares": 1000}},
    }
    monkeypatch.setattr(
        market_client,
        "get_market_snapshots",
        lambda stock_codes, market_date: snapshots_by_date[market_date],
    )

    market_date, snapshots = market_client.get_latest_market_snapshots(
        ["005930"],
        start_date=date(2026, 1, 5),
        max_lookback_days=3,
    )

    assert market_date == "20260103"
    assert "005930" in snapshots


def test_market_snapshot_search_continues_after_temporary_request_failure(monkeypatch):
    calls = []

    def get_snapshots(stock_codes, market_date):
        calls.append(market_date)
        if market_date == "20260105":
            raise market_client.MarketDataUnavailableError("20260105: KRX 응답이 비어 있습니다.")
        return {"005930": {"closing_price": 100.0, "listed_shares": 1000}}

    monkeypatch.setattr(market_client, "get_market_snapshots", get_snapshots)

    market_date, _ = market_client.get_latest_market_snapshots(
        ["005930"],
        start_date=date(2026, 1, 5),
        max_lookback_days=2,
    )

    assert market_date == "20260104"
    assert calls == ["20260105", "20260104"]


def test_market_snapshot_search_reports_range_and_reason_when_exhausted(monkeypatch):
    monkeypatch.setattr(
        market_client,
        "get_market_snapshots",
        lambda *args: (_ for _ in ()).throw(
            market_client.MarketDataUnavailableError("KRX 응답이 비어 있습니다.")
        ),
    )

    with pytest.raises(RuntimeError, match="조회 범위=20260105~20260103") as error:
        market_client.get_latest_market_snapshots(
            ["005930"],
            start_date=date(2026, 1, 5),
            max_lookback_days=3,
        )

    assert "KRX 응답이 비어 있습니다" in str(error.value)
