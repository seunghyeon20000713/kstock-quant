from datetime import date, datetime

from database import SessionLocal
from metric_repository import save_stock_metrics_batch
from models import MetricSyncRun
from ranking_snapshot_repository import save_ranking_snapshots
from stock_repository import save_stocks


def record_failed_metric_sync_run(
    *,
    started_at: datetime,
    finished_at: datetime,
    krx_market_date: date | None,
    target_count: int,
    success_count: int,
    error_summary: str,
    data_unavailable_count: int = 0,
    transient_failure_count: int = 0,
) -> None:
    """Persist only run metadata after a collection or publish failure."""
    db = SessionLocal()

    try:
        with db.begin():
            db.add(
                MetricSyncRun(
                    started_at=started_at,
                    finished_at=finished_at,
                    krx_market_date=krx_market_date,
                    target_count=target_count,
                    success_count=success_count,
                    failure_count=target_count - success_count,
                    data_unavailable_count=data_unavailable_count,
                    transient_failure_count=transient_failure_count,
                    status="failed",
                    error_summary=error_summary,
                )
            )
    finally:
        db.close()


def publish_successful_metric_sync(
    *,
    started_at: datetime,
    finished_at: datetime,
    krx_market_date: date,
    universe: list[dict],
    metrics: list[dict],
    rankings: list[dict],
    data_unavailable_count: int = 0,
) -> int:
    """Atomically publish one complete, validated KOSPI ranking run."""
    db = SessionLocal()

    try:
        with db.begin():
            run = MetricSyncRun(
                started_at=started_at,
                finished_at=finished_at,
                krx_market_date=krx_market_date,
                target_count=len(universe),
                success_count=len(metrics),
                failure_count=0,
                data_unavailable_count=data_unavailable_count,
                transient_failure_count=0,
                status="success",
                error_summary=None,
            )
            db.add(run)
            db.flush()

            save_stocks(universe, db=db)
            save_stock_metrics_batch(metrics, db=db)
            save_ranking_snapshots(
                krx_market_date,
                rankings,
                metric_sync_run_id=run.id,
                db=db,
            )

            return run.id
    finally:
        db.close()
