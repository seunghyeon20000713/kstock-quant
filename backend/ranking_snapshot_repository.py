from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from database import SessionLocal
from models import RankingSnapshot


def save_ranking_snapshots(
    snapshot_date: date,
    rankings: list[dict],
    metric_sync_run_id: int | None = None,
    db: Session | None = None,
) -> None:
    owns_session = db is None
    session = db or SessionLocal()

    try:
        values = [
            {
                "snapshot_date": snapshot_date,
                "stock_code": ranking["stock_code"],
                "metric_sync_run_id": metric_sync_run_id,
                "rank": rank,
                "total_score": ranking["total_score"],
                "quality_score": ranking.get("quality_score"),
                "value_score": ranking.get("value_score"),
                "momentum_score": ranking.get("momentum_component"),
            }
            for rank, ranking in enumerate(rankings, start=1)
        ]
        if values:
            statement = insert(RankingSnapshot).values(values)
            statement = statement.on_conflict_do_update(
                index_elements=["snapshot_date", "stock_code"],
                set_={
                    "metric_sync_run_id": statement.excluded.metric_sync_run_id,
                    "rank": statement.excluded.rank,
                    "total_score": statement.excluded.total_score,
                    "quality_score": statement.excluded.quality_score,
                    "value_score": statement.excluded.value_score,
                    "momentum_score": statement.excluded.momentum_score,
                },
            )
            session.execute(statement)

        if owns_session:
            session.commit()
    except Exception:
        if owns_session:
            session.rollback()
        raise
    finally:
        if owns_session:
            session.close()


def get_ranking_history(
    stock_code: str,
    limit: int = 30,
) -> list[dict]:
    db = SessionLocal()

    try:
        records = db.scalars(
            select(RankingSnapshot)
            .where(RankingSnapshot.stock_code == stock_code)
            .order_by(desc(RankingSnapshot.snapshot_date))
            .limit(limit)
        ).all()

        return [
            {
                "snapshot_date": record.snapshot_date.isoformat(),
                "rank": record.rank,
                "total_score": record.total_score,
                "quality_score": record.quality_score,
                "value_score": record.value_score,
                "momentum_score": record.momentum_score,
            }
            for record in reversed(records)
        ]

    finally:
        db.close()
