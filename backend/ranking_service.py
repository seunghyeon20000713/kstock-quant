from sqlalchemy import func, select

from database import SessionLocal
from models import StockMetric
from quant_scoring import calculate_rankings


def get_latest_rankings() -> list[dict]:
    db = SessionLocal()

    try:
        latest_date = db.scalar(select(func.max(StockMetric.measured_at)))

        if latest_date is None:
            return []

        records = db.scalars(
            select(StockMetric).where(
                StockMetric.measured_at == latest_date
            )
        ).all()

        metrics = [
            {
                "stock_code": record.stock_code,
                "roe": record.roe,
                "per": record.per,
                "pbr": record.pbr,
                "momentum_score": record.momentum_score,
            }
            for record in records
        ]

        return calculate_rankings(metrics)

    finally:
        db.close()
        