from sqlalchemy import func, select

from database import SessionLocal
from models import Stock, StockMetric
from quant_scoring import calculate_rankings


def get_latest_rankings() -> list[dict]:
    db = SessionLocal()

    try:
        latest_date = db.scalar(
            select(func.max(StockMetric.measured_at))
        )

        if latest_date is None:
            return []

        records = db.execute(
            select(StockMetric, Stock.company)
            .outerjoin(
                Stock,
                Stock.stock_code == StockMetric.stock_code,
            )
            .where(StockMetric.measured_at == latest_date)
        ).all()

        metrics = [
            {
                "company": company or f"종목코드 {metric.stock_code}",
                "stock_code": metric.stock_code,
                "roe": metric.roe,
                "per": metric.per,
                "pbr": metric.pbr,
                "momentum_score": metric.momentum_score,
            }
            for metric, company in records
        ]

        return calculate_rankings(metrics)

    finally:
        db.close()


def get_ranking_detail(stock_code: str) -> dict | None:
    rankings = get_latest_rankings()

    for rank, ranking in enumerate(rankings, start=1):
        if ranking["stock_code"] == stock_code:
            return {
                **ranking,
                "rank": rank,
            }

    return None