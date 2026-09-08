from datetime import date

import pytest

from jobs import sync_sample_metrics
from metric_collection_errors import DataUnavailableError
import financial_client


def make_stock(index: int) -> dict:
    return {
        "stock_code": f"{index:06d}",
        "corp_code": f"{index:08d}",
        "company": f"테스트{index}",
        "market": "KOSPI",
    }


class FakeOpenDartResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_opendart_no_data_response_is_data_unavailable_and_backfilled(monkeypatch):
    monkeypatch.setattr(
        financial_client.httpx,
        "get",
        lambda *args, **kwargs: FakeOpenDartResponse(
            {"status": "013", "message": "조회된 데이타가 없습니다."}
        ),
    )

    with pytest.raises(DataUnavailableError, match="무데이터"):
        financial_client.get_profitability_indicators("00000001", "2025")

    candidates = [make_stock(index) for index in range(1, 102)]
    snapshots = {
        stock["stock_code"]: {"closing_price": 100.0, "listed_shares": 1000}
        for stock in candidates
    }
    published = {}
    monkeypatch.setattr(sync_sample_metrics, "get_universe_size", lambda: 100)
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_kospi_universe_candidates",
        lambda market_date: candidates,
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_latest_market_snapshots",
        lambda stock_codes, start_date=None, **kwargs: ("20260102", snapshots),
    )
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", lambda seconds: None)

    def collect(stock_info, *_):
        if stock_info["stock_code"] == "000001":
            raise DataUnavailableError("OpenDART 재무지표 무데이터 응답")
        return {
            "stock_code": stock_info["stock_code"],
            "roe": 10.0,
            "eps": 100.0,
            "per": 10.0,
            "pbr": 1.0,
            "momentum_score": 5.0,
            "total_score": None,
        }

    monkeypatch.setattr(sync_sample_metrics, "collect_stock_metric", collect)
    monkeypatch.setattr(
        sync_sample_metrics,
        "publish_successful_metric_sync",
        lambda **kwargs: published.update(kwargs) or 1,
    )

    sync_sample_metrics.main()

    assert len(published["universe"]) == 100
    assert published["universe"][0]["stock_code"] == "000002"
    assert published["data_unavailable_count"] == 1


def test_data_unavailable_candidates_are_replaced_before_publishing(monkeypatch):
    candidates = [make_stock(index) for index in range(1, 104)]
    snapshots = {
        stock["stock_code"]: {"closing_price": 100.0, "listed_shares": 1000}
        for stock in candidates
    }
    published = {}

    monkeypatch.setattr(sync_sample_metrics, "get_universe_size", lambda: 100)
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_kospi_universe_candidates",
        lambda market_date: candidates,
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_latest_market_snapshots",
        lambda stock_codes, start_date=None, **kwargs: ("20260102", snapshots),
    )
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", lambda seconds: None)

    def collect(stock_info, *_):
        if stock_info["stock_code"] in {"000001", "000002", "000003"}:
            raise DataUnavailableError("필수 재무 항목 없음")
        return {
            "stock_code": stock_info["stock_code"],
            "roe": 10.0,
            "eps": 100.0,
            "per": 10.0,
            "pbr": 1.0,
            "momentum_score": 5.0,
            "total_score": None,
        }

    monkeypatch.setattr(sync_sample_metrics, "collect_stock_metric", collect)
    monkeypatch.setattr(
        sync_sample_metrics,
        "publish_successful_metric_sync",
        lambda **kwargs: published.update(kwargs) or 99,
    )

    sync_sample_metrics.main()

    assert len(published["universe"]) == 100
    assert [stock["stock_code"] for stock in published["universe"][:2]] == [
        "000004",
        "000005",
    ]
    assert published["data_unavailable_count"] == 3


def test_transient_failure_does_not_publish_after_data_unavailable_candidates(monkeypatch):
    candidates = [make_stock(index) for index in range(1, 103)]
    snapshots = {
        stock["stock_code"]: {"closing_price": 100.0, "listed_shares": 1000}
        for stock in candidates
    }

    monkeypatch.setattr(sync_sample_metrics, "get_universe_size", lambda: 100)
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_kospi_universe_candidates",
        lambda market_date: candidates,
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_latest_market_snapshots",
        lambda stock_codes, start_date=None, **kwargs: ("20260102", snapshots),
    )
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(
        sync_sample_metrics,
        "collect_stock_metric",
        lambda *args: (_ for _ in ()).throw(RuntimeError("mock API failure")),
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "publish_successful_metric_sync",
        lambda **kwargs: pytest.fail("transient failure must not publish"),
    )

    with pytest.raises(RuntimeError, match="수집 실패"):
        sync_sample_metrics.main()
