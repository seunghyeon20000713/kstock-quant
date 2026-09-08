import pytest
import requests

import config
from jobs import sync_sample_metrics
from universe_service import get_top_kospi_universe


def test_universe_size_defaults_to_twenty_and_allows_one_hundred(monkeypatch):
    monkeypatch.delenv("UNIVERSE_SIZE", raising=False)
    assert config.get_universe_size() == 20

    monkeypatch.setenv("UNIVERSE_SIZE", "100")
    assert config.get_universe_size() == 100


@pytest.mark.parametrize("value", ["0", "101", "invalid"])
def test_universe_size_rejects_values_outside_one_to_one_hundred(monkeypatch, value):
    monkeypatch.setenv("UNIVERSE_SIZE", value)

    with pytest.raises(RuntimeError, match="UNIVERSE_SIZE"):
        config.get_universe_size()


def test_universe_excludes_preferred_duplicates_and_missing_dart_then_backfills(monkeypatch):
    candidates = [
        {"stock_code": "000001", "company": "우선주우", "market": "KOSPI", "market_cap": 1000},
        {"stock_code": "000006", "company": "현대차2우B", "market": "KOSPI", "market_cap": 950},
        {"stock_code": "000002", "company": "미매핑", "market": "KOSPI", "market_cap": 900},
        {"stock_code": "000003", "company": "첫종목", "market": "KOSPI", "market_cap": 800},
        {"stock_code": "000003", "company": "중복종목", "market": "KOSPI", "market_cap": 700},
        {"stock_code": "000004", "company": "둘째종목", "market": "KOSPI", "market_cap": 600},
        {"stock_code": "000005", "company": "셋째종목", "market": "KOSPI", "market_cap": 500},
    ]
    monkeypatch.setattr(
        "universe_service.get_corp_codes_by_stock_code",
        lambda: {
            "000003": {"corp_code": "00000003", "company": "첫종목"},
            "000004": {"corp_code": "00000004", "company": "둘째종목"},
            "000005": {"corp_code": "00000005", "company": "셋째종목"},
        },
    )
    requested_limits = []

    def fake_top_stocks(market_date, limit):
        requested_limits.append(limit)
        return candidates

    monkeypatch.setattr("universe_service.get_top_kospi_stocks", fake_top_stocks)

    universe = get_top_kospi_universe("20260102", limit=3)

    assert [stock["stock_code"] for stock in universe] == ["000003", "000004", "000005"]
    assert requested_limits == [None]


def test_metric_collection_retries_limited_times_without_external_calls(monkeypatch):
    attempts = []
    sleeps = []

    def flaky_collect(*args):
        attempts.append(args[0]["stock_code"])
        if len(attempts) < 3:
            raise requests.ConnectionError("mock temporary failure")
        return {"stock_code": "000001"}

    monkeypatch.setattr(sync_sample_metrics, "collect_stock_metric", flaky_collect)
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", sleeps.append)

    result = sync_sample_metrics.collect_stock_metric_with_retry(
        {"stock_code": "000001"}, {}, {}
    )

    assert result == {"stock_code": "000001"}
    assert attempts == ["000001", "000001", "000001"]
    assert sleeps == [0.25, 0.5]
