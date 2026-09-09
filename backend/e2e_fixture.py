"""Seed an isolated SQLite database for browser E2E tests only."""
from datetime import date, datetime
import os

database_url = os.environ.get("DATABASE_URL", "")
if not (
    database_url.startswith("sqlite")
    and "kstock-quant-e2e" in database_url
):
    raise RuntimeError("E2E fixture requires an isolated kstock-quant-e2e SQLite database.")

from database import SessionLocal, engine
from models import Base, Disclosure, MetricSyncRun, RankingSnapshot, Stock, StockMetric


SNAPSHOT_DATE = date(2026, 1, 5)
FIXTURE_STOCKS = [
    ("005930", "00126380", "테스트전자", 1, 82.0),
    ("000660", "00164779", "테스트메모리", 2, 68.0),
    ("005380", "00164742", "테스트자동차", 3, 52.0),
]


def main() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        with db.begin():
            run = MetricSyncRun(
                started_at=datetime(2026, 1, 5, 18, 0),
                finished_at=datetime(2026, 1, 5, 18, 1),
                krx_market_date=SNAPSHOT_DATE,
                target_count=len(FIXTURE_STOCKS),
                success_count=len(FIXTURE_STOCKS),
                failure_count=0,
                status="success",
                error_summary=None,
            )
            db.add(run)
            db.flush()

            for stock_code, corp_code, company, rank, total_score in FIXTURE_STOCKS:
                db.add(
                    Stock(
                        stock_code=stock_code,
                        corp_code=corp_code,
                        company=company,
                        market="KOSPI",
                    )
                )
                db.add(
                    StockMetric(
                        stock_code=stock_code,
                        measured_at=SNAPSHOT_DATE,
                        roe=12.0,
                        eps=1000.0,
                        per=10.0,
                        pbr=1.2,
                        momentum_score=8.0,
                        total_score=total_score,
                    )
                )
                db.add(
                    RankingSnapshot(
                        metric_sync_run_id=run.id,
                        snapshot_date=SNAPSHOT_DATE,
                        stock_code=stock_code,
                        rank=rank,
                        total_score=total_score,
                        quality_score=total_score,
                        value_score=total_score,
                        momentum_score=total_score,
                    )
                )

            db.add(
                Disclosure(
                    company="테스트전자",
                    stock_code="005930",
                    receipt_no="202601050001",
                    report_name="테스트 정기공시",
                    received_at=SNAPSHOT_DATE,
                )
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
