from sqlalchemy import select

from database import SessionLocal
from models import (
    MetricSyncRun,
    RankingSnapshot,
    Stock,
    UserFavorite,
    UserNotification,
)
from user_notification_settings_repository import (
    DEFAULT_NOTIFICATION_SETTINGS,
    get_notification_settings_by_user_ids,
)

def create_ranking_change_notifications(metric_sync_run_id: int) -> int:
    """Create idempotent favorite alerts after a successfully published run."""
    db = SessionLocal()
    try:
        with db.begin():
            current_run = db.get(MetricSyncRun, metric_sync_run_id)
            if current_run is None or current_run.status != "success":
                return 0

            previous_run = db.scalars(
                select(MetricSyncRun)
                .where(
                    MetricSyncRun.status == "success",
                    MetricSyncRun.krx_market_date < current_run.krx_market_date,
                )
                .order_by(MetricSyncRun.krx_market_date.desc(), MetricSyncRun.id.desc())
                .limit(1)
            ).first()
            if previous_run is None:
                return 0

            current_snapshots = db.scalars(
                select(RankingSnapshot).where(
                    RankingSnapshot.metric_sync_run_id == current_run.id,
                )
            ).all()
            previous_by_stock_code = {
                snapshot.stock_code: snapshot
                for snapshot in db.scalars(
                    select(RankingSnapshot).where(
                        RankingSnapshot.metric_sync_run_id == previous_run.id,
                    )
                ).all()
            }
            favorites_by_stock_code: dict[str, list[int]] = {}
            for favorite in db.scalars(select(UserFavorite)).all():
                favorites_by_stock_code.setdefault(favorite.stock_code, []).append(
                    favorite.user_id
                )
            settings_by_user_id = get_notification_settings_by_user_ids(
                {
                    user_id
                    for user_ids in favorites_by_stock_code.values()
                    for user_id in user_ids
                }
            )
            company_by_stock_code = dict(
                db.execute(select(Stock.stock_code, Stock.company)).all()
            )

            created_count = 0
            for current in current_snapshots:
                previous = previous_by_stock_code.get(current.stock_code)
                user_ids = favorites_by_stock_code.get(current.stock_code, [])
                if previous is None or not user_ids:
                    continue

                rank_change = previous.rank - current.rank
                score_change = current.total_score - previous.total_score

                for user_id in user_ids:
                    settings = settings_by_user_id.get(
                        user_id,
                        DEFAULT_NOTIFICATION_SETTINGS,
                    )
                    notification_types: list[str] = []
                    if (
                        settings["notify_rank_up"]
                        and rank_change >= settings["rank_change_threshold"]
                    ):
                        notification_types.append("rank_up")
                    elif (
                        settings["notify_rank_down"]
                        and rank_change <= -settings["rank_change_threshold"]
                    ):
                        notification_types.append("rank_down")
                    if (
                        settings["notify_score_up"]
                        and score_change >= settings["score_change_threshold"]
                    ):
                        notification_types.append("score_up")
                    elif (
                        settings["notify_score_down"]
                        and score_change <= -settings["score_change_threshold"]
                    ):
                        notification_types.append("score_down")

                    for notification_type in notification_types:
                        existing = db.scalar(
                            select(UserNotification.id).where(
                                UserNotification.user_id == user_id,
                                UserNotification.stock_code == current.stock_code,
                                UserNotification.ranking_snapshot_id == current.id,
                                UserNotification.notification_type == notification_type,
                            )
                        )
                        if existing is not None:
                            continue
                        db.add(
                            UserNotification(
                                user_id=user_id,
                                stock_code=current.stock_code,
                                company=company_by_stock_code.get(
                                    current.stock_code,
                                    current.stock_code,
                                ),
                                ranking_snapshot_id=current.id,
                                snapshot_date=current.snapshot_date,
                                notification_type=notification_type,
                                previous_rank=previous.rank,
                                current_rank=current.rank,
                                previous_total_score=previous.total_score,
                                current_total_score=current.total_score,
                            )
                        )
                        created_count += 1
            return created_count
    finally:
        db.close()
