from sqlalchemy import and_, desc, func, select

from database import SessionLocal
from models import MetricSyncRun, RankingSnapshot, Stock, StockMetric
from ranking_interpretation import add_ranking_interpretation
from quant_scoring import calculate_rankings


def get_latest_rankings() -> list[dict]:
    db = SessionLocal()

    try:
        latest_run = db.scalar(
            select(MetricSyncRun)
            .where(MetricSyncRun.status == "success")
            .order_by(
                desc(MetricSyncRun.finished_at),
                desc(MetricSyncRun.id),
            )
            .limit(1)
        )

        if latest_run is not None:
            records = db.execute(
                select(RankingSnapshot, StockMetric, Stock.company)
                .join(
                    StockMetric,
                    and_(
                        StockMetric.stock_code == RankingSnapshot.stock_code,
                        StockMetric.measured_at == latest_run.krx_market_date,
                    ),
                )
                .outerjoin(
                    Stock,
                    Stock.stock_code == RankingSnapshot.stock_code,
                )
                .where(RankingSnapshot.metric_sync_run_id == latest_run.id)
                .order_by(RankingSnapshot.rank)
            ).all()

            return [
                add_ranking_interpretation(
                    {
                        "company": company or f"종목코드 {metric.stock_code}",
                        "stock_code": metric.stock_code,
                        "roe": metric.roe,
                        "per": metric.per,
                        "pbr": metric.pbr,
                        "momentum_score": metric.momentum_score,
                        "quality_score": snapshot.quality_score,
                        "value_score": snapshot.value_score,
                        "momentum_component": snapshot.momentum_score,
                        "total_score": snapshot.total_score,
                        "rank": snapshot.rank,
                    }
                )
                for snapshot, metric, company in records
            ]

        # Legacy fallback remains available until the first successful atomic run.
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

        return [
            add_ranking_interpretation(ranking)
            for ranking in calculate_rankings(metrics)
        ]

    finally:
        db.close()


def get_ranking_detail(stock_code: str) -> dict | None:
    rankings = get_latest_rankings()

    for rank, ranking in enumerate(rankings, start=1):
        if ranking["stock_code"] == stock_code:
            return {
                **ranking,
                "rank": ranking.get("rank", rank),
                "universe_size": len(rankings),
            }

    return None
