from datetime import date

from sqlalchemy import desc, select

from database import SessionLocal
from models import RankingSnapshot


def save_ranking_snapshots(
    snapshot_date: date,
    rankings: list[dict],
) -> None:
    db = SessionLocal()

    try:
        for rank, ranking in enumerate(rankings, start=1):
            existing = db.scalar(
                select(RankingSnapshot).where(
                    RankingSnapshot.snapshot_date == snapshot_date,
                    RankingSnapshot.stock_code == ranking["stock_code"],
                )
            )

            values = {
                "rank": rank,
                "total_score": ranking["total_score"],
                "quality_score": ranking.get("quality_score"),
                "value_score": ranking.get("value_score"),
                "momentum_score": ranking.get("momentum_component"),
            }

            if existing:
                for field_name, value in values.items():
                    setattr(existing, field_name, value)
            else:
                db.add(
                    RankingSnapshot(
                        snapshot_date=snapshot_date,
                        stock_code=ranking["stock_code"],
                        **values,
                    )
                )

        db.commit()

    finally:
        db.close()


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