from sqlalchemy import select

from database import SessionLocal
from models import UserRankingStrategy


DEFAULT_STRATEGY = {
    "quality_weight": 1 / 3,
    "value_weight": 1 / 3,
    "momentum_weight": 1 / 3,
}


def get_user_ranking_strategy(user_id: int) -> dict:
    db = SessionLocal()

    try:
        strategy = db.scalar(
            select(UserRankingStrategy).where(UserRankingStrategy.user_id == user_id)
        )
        if strategy is None:
            return DEFAULT_STRATEGY.copy()
        return {
            "quality_weight": strategy.quality_weight,
            "value_weight": strategy.value_weight,
            "momentum_weight": strategy.momentum_weight,
        }
    finally:
        db.close()


def save_user_ranking_strategy(
    user_id: int,
    *,
    quality_weight: float,
    value_weight: float,
    momentum_weight: float,
) -> dict:
    db = SessionLocal()

    try:
        strategy = db.scalar(
            select(UserRankingStrategy).where(UserRankingStrategy.user_id == user_id)
        )
        if strategy is None:
            strategy = UserRankingStrategy(
                user_id=user_id,
                quality_weight=quality_weight,
                value_weight=value_weight,
                momentum_weight=momentum_weight,
            )
            db.add(strategy)
        else:
            strategy.quality_weight = quality_weight
            strategy.value_weight = value_weight
            strategy.momentum_weight = momentum_weight

        db.commit()
        return {
            "quality_weight": strategy.quality_weight,
            "value_weight": strategy.value_weight,
            "momentum_weight": strategy.momentum_weight,
        }
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
