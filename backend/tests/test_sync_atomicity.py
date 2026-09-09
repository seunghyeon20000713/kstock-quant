from datetime import date, datetime

import pytest

from database import SessionLocal
from jobs import sync_sample_metrics
from models import MetricSyncRun, RankingSnapshot, Stock, StockMetric
from ranking_service import get_latest_rankings


def seed_successful_snapshot() -> list[dict]:
    snapshot_date = date(2026, 1, 2)
    db = SessionLocal()
    try:
        run = MetricSyncRun(
            started_at=datetime(2026, 1, 2, 18, 0),
            finished_at=datetime(2026, 1, 2, 18, 1),
            krx_market_date=snapshot_date,
            target_count=1,
            success_count=1,
            failure_count=0,
            status="success",
            error_summary=None,
        )
        db.add(run)
        db.flush()
        db.add(Stock(stock_code="005930", corp_code="00126380", company="테스트종목"))
        db.add(
            StockMetric(
                stock_code="005930",
                measured_at=snapshot_date,
                roe=10.0,
                eps=100.0,
                per=10.0,
                pbr=1.0,
                momentum_score=5.0,
                total_score=None,
            )
        )
        db.add(
            RankingSnapshot(
                metric_sync_run_id=run.id,
                snapshot_date=snapshot_date,
                stock_code="005930",
                rank=1,
                total_score=80.0,
                quality_score=80.0,
                value_score=80.0,
                momentum_score=80.0,
            )
        )
        db.commit()
    finally:
        db.close()

    return get_latest_rankings()


def test_collection_failure_does_not_replace_latest_successful_snapshot(monkeypatch):
    previous_rankings = seed_successful_snapshot()
    assert previous_rankings[0]["score_grade"] == "우수"
    assert previous_rankings[0]["strongest_factor"] == "품질"
    assert previous_rankings[0]["weakest_factor"] == "품질"
    assert previous_rankings[0]["risk_warnings"] == []

    universe = [
        {
            "stock_code": f"{index:06d}",
            "corp_code": f"{index:08d}",
            "company": f"테스트{index}",
            "market": "KOSPI",
        }
        for index in range(1, 21)
    ]
    snapshots = {
        stock["stock_code"]: {"closing_price": 100.0, "listed_shares": 1000}
        for stock in universe
    }

    monkeypatch.setattr(
        sync_sample_metrics,
        "get_latest_market_snapshots",
        lambda stock_codes, start_date=None, **kwargs: ("20260102", snapshots),
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_kospi_universe_candidates",
        lambda market_date: universe,
    )
    monkeypatch.setattr(sync_sample_metrics, "get_universe_size", lambda: 20)
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(
        sync_sample_metrics,
        "collect_stock_metric",
        lambda *args: (_ for _ in ()).throw(RuntimeError("mock collection failure")),
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "publish_successful_metric_sync",
        lambda **kwargs: pytest.fail("failed collection must not publish"),
    )

    with pytest.raises(RuntimeError, match="수집 실패"):
        sync_sample_metrics.main()

    assert get_latest_rankings() == previous_rankings

    db = SessionLocal()
    try:
        failed_run = db.query(MetricSyncRun).filter_by(status="failed").one()
        assert failed_run.success_count == 0
        assert failed_run.failure_count == 20
        assert db.query(RankingSnapshot).count() == 1
    finally:
        db.close()


def test_notification_failure_does_not_turn_a_published_run_into_failure(monkeypatch):
    universe = [
        {
            "stock_code": f"{index:06d}",
            "corp_code": f"{index:08d}",
            "company": f"테스트{index}",
            "market": "KOSPI",
        }
        for index in range(1, 21)
    ]
    snapshots = {
        stock["stock_code"]: {"closing_price": 100.0, "listed_shares": 1000}
        for stock in universe
    }

    monkeypatch.setattr(
        sync_sample_metrics,
        "get_latest_market_snapshots",
        lambda stock_codes, start_date=None, **kwargs: ("20260102", snapshots),
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "get_kospi_universe_candidates",
        lambda market_date: universe,
    )
    monkeypatch.setattr(sync_sample_metrics, "get_universe_size", lambda: 20)
    monkeypatch.setattr(sync_sample_metrics.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(
        sync_sample_metrics,
        "collect_stock_metric",
        lambda stock, *_: {
            "stock_code": stock["stock_code"],
            "roe": 10.0,
            "eps": 100.0,
            "per": 10.0,
            "pbr": 1.0,
            "momentum_score": 5.0,
            "total_score": None,
        },
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "publish_successful_metric_sync",
        lambda **kwargs: 77,
    )
    monkeypatch.setattr(
        sync_sample_metrics,
        "create_ranking_change_notifications",
        lambda run_id: (_ for _ in ()).throw(RuntimeError("mock notification failure")),
    )

    sync_sample_metrics.main()
