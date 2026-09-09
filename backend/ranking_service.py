from sqlalchemy import and_, desc, func, select

from database import SessionLocal
from models import MetricSyncRun, RankingSnapshot, Stock, StockMetric
from ranking_interpretation import add_ranking_interpretation
from quant_scoring import calculate_rankings


def get_latest_rankings() -> list[dict]:
    db = SessionLocal()

    try:
        has_ranking_snapshots = (
            select(RankingSnapshot.id)
            .where(RankingSnapshot.metric_sync_run_id == MetricSyncRun.id)
            .exists()
        )
        latest_run = db.scalar(
            select(MetricSyncRun)
            .where(
                MetricSyncRun.status == "success",
                MetricSyncRun.krx_market_date.is_not(None),
                has_ranking_snapshots,
            )
            .order_by(
                desc(MetricSyncRun.krx_market_date),
                desc(MetricSyncRun.finished_at),
                desc(MetricSyncRun.id),
            )
            .limit(1)
        )

        if latest_run is not None:
            previous_run = db.scalar(
                select(MetricSyncRun)
                .where(
                    MetricSyncRun.status == "success",
                    MetricSyncRun.krx_market_date < latest_run.krx_market_date,
                    has_ranking_snapshots,
                )
                .order_by(desc(MetricSyncRun.krx_market_date), desc(MetricSyncRun.finished_at), desc(MetricSyncRun.id))
                .limit(1)
            )
            previous_snapshots = {}
            if previous_run is not None:
                previous_snapshots = {
                    snapshot.stock_code: snapshot
                    for snapshot in db.scalars(select(RankingSnapshot).where(RankingSnapshot.metric_sync_run_id == previous_run.id)).all()
                }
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

            rankings = []
            for snapshot, metric, company in records:
                previous = previous_snapshots.get(snapshot.stock_code)
                rank_change = previous.rank - snapshot.rank if previous else None
                score_change = snapshot.total_score - previous.total_score if previous else None
                change_status = "unavailable" if previous_run is None else ("new" if previous is None else ("up" if rank_change > 0 else "down" if rank_change < 0 else "same"))
                rankings.append(add_ranking_interpretation(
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
                        "previous_rank": previous.rank if previous else None,
                        "rank_change": rank_change,
                        "previous_total_score": previous.total_score if previous else None,
                        "score_change": score_change,
                        "change_status": change_status,
                        "comparison_snapshot_date": previous_run.krx_market_date.isoformat() if previous_run else None,
                    }
                ))
            return rankings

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

        # Legacy metrics have no successful snapshot history to compare.  Keep
        # the response shape stable while explicitly declining to infer change.
        return [
            add_ranking_interpretation(
                {
                    **ranking,
                    "previous_rank": None,
                    "rank_change": None,
                    "previous_total_score": None,
                    "score_change": None,
                    "change_status": "unavailable",
                    "comparison_snapshot_date": None,
                }
            )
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
