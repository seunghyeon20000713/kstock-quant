from datetime import date, datetime, timedelta

from database import SessionLocal
from models import MetricSyncRun, RankingSnapshot, Stock, StockMetric
from ranking_service import get_latest_rankings


def _add_successful_run(db, snapshot_date: date, finished_at: datetime) -> MetricSyncRun:
    run = MetricSyncRun(
        started_at=finished_at - timedelta(minutes=1),
        finished_at=finished_at,
        krx_market_date=snapshot_date,
        target_count=4,
        success_count=4,
        failure_count=0,
        status="success",
        error_summary=None,
    )
    db.add(run)
    db.flush()
    return run


def _add_snapshot(db, run: MetricSyncRun, stock_code: str, rank: int, total_score: float) -> None:
    db.add(Stock(
        stock_code=stock_code,
        corp_code=f"corp-{stock_code}",
        company=f"종목{stock_code}",
    ))
    db.add(StockMetric(
        stock_code=stock_code,
        measured_at=run.krx_market_date,
        roe=10.0,
        eps=100.0,
        per=10.0,
        pbr=1.0,
        momentum_score=5.0,
        total_score=total_score,
    ))
    db.add(RankingSnapshot(
        metric_sync_run_id=run.id,
        snapshot_date=run.krx_market_date,
        stock_code=stock_code,
        rank=rank,
        total_score=total_score,
        quality_score=total_score,
        value_score=total_score,
        momentum_score=total_score,
    ))


def test_rankings_compare_latest_snapshot_to_previous_trading_day_only():
    db = SessionLocal()
    try:
        previous_date = date(2026, 1, 2)
        latest_date = date(2026, 1, 5)
        # The older run finishes later, proving selection follows snapshot date,
        # rather than an arbitrary job completion timestamp.
        previous_run = _add_successful_run(db, previous_date, datetime(2026, 1, 6, 9, 0))
        latest_run = _add_successful_run(db, latest_date, datetime(2026, 1, 5, 18, 0))

        for code, rank, score in [
            ("000001", 4, 70.0),
            ("000002", 2, 65.0),
            ("000003", 3, 55.0),
        ]:
            _add_snapshot(db, previous_run, code, rank, score)

        for code, rank, score in [
            ("000001", 1, 81.0),
            ("000002", 4, 60.0),
            ("000003", 3, 55.0),
            ("000004", 2, 75.0),
        ]:
            if code in {"000001", "000002", "000003"}:
                db.add(StockMetric(
                    stock_code=code,
                    measured_at=latest_date,
                    roe=10.0,
                    eps=100.0,
                    per=10.0,
                    pbr=1.0,
                    momentum_score=5.0,
                    total_score=score,
                ))
                db.add(RankingSnapshot(
                    metric_sync_run_id=latest_run.id,
                    snapshot_date=latest_date,
                    stock_code=code,
                    rank=rank,
                    total_score=score,
                    quality_score=score,
                    value_score=score,
                    momentum_score=score,
                ))
            else:
                _add_snapshot(db, latest_run, code, rank, score)
        db.commit()
    finally:
        db.close()

    rankings = {item["stock_code"]: item for item in get_latest_rankings()}

    assert rankings["000001"]["previous_rank"] == 4
    assert rankings["000001"]["rank_change"] == 3
    assert rankings["000001"]["previous_total_score"] == 70.0
    assert rankings["000001"]["score_change"] == 11.0
    assert rankings["000001"]["change_status"] == "up"
    assert rankings["000001"]["comparison_snapshot_date"] == "2026-01-02"
    assert rankings["000002"]["change_status"] == "down"
    assert rankings["000002"]["rank_change"] == -2
    assert rankings["000002"]["score_change"] == -5.0
    assert rankings["000003"]["change_status"] == "same"
    assert rankings["000003"]["rank_change"] == 0
    assert rankings["000004"]["change_status"] == "new"
    assert rankings["000004"]["previous_rank"] is None


def test_rankings_without_a_previous_successful_snapshot_are_unavailable():
    db = SessionLocal()
    try:
        run = _add_successful_run(db, date(2026, 1, 5), datetime(2026, 1, 5, 18, 0))
        _add_snapshot(db, run, "000001", 1, 80.0)
        db.commit()
    finally:
        db.close()

    ranking = get_latest_rankings()[0]

    assert ranking["change_status"] == "unavailable"
    assert ranking["previous_rank"] is None
    assert ranking["rank_change"] is None
    assert ranking["previous_total_score"] is None
    assert ranking["score_change"] is None
    assert ranking["comparison_snapshot_date"] is None
