from sqlalchemy import select

from database import SessionLocal
from models import StockMetric


def save_stock_metric(metric: dict) -> None:
    db = SessionLocal()

    try:
        existing = db.scalar(
            select(StockMetric).where(
                StockMetric.stock_code == metric["stock_code"],
                StockMetric.measured_at == metric["measured_at"],
            )
        )

        if existing:
            existing.roe = metric.get("roe")
            existing.eps = metric.get("eps")
            existing.per = metric.get("per")
            existing.pbr = metric.get("pbr")
            existing.momentum_score = metric.get("momentum_score")
            existing.total_score = metric.get("total_score")
        else:
            db.add(StockMetric(**metric))

        db.commit()

    finally:
        db.close()
            