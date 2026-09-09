from sqlalchemy import select

from database import SessionLocal
from models import UserNotificationSettings


DEFAULT_NOTIFICATION_SETTINGS = {
    "rank_change_threshold": 5,
    "score_change_threshold": 10,
    "notify_rank_up": True,
    "notify_rank_down": True,
    "notify_score_up": True,
    "notify_score_down": True,
}


def serialize_settings(settings: UserNotificationSettings) -> dict:
    return {
        "rank_change_threshold": settings.rank_change_threshold,
        "score_change_threshold": settings.score_change_threshold,
        "notify_rank_up": settings.notify_rank_up,
        "notify_rank_down": settings.notify_rank_down,
        "notify_score_up": settings.notify_score_up,
        "notify_score_down": settings.notify_score_down,
    }


def get_user_notification_settings(user_id: int) -> dict:
    db = SessionLocal()
    try:
        settings = db.scalar(
            select(UserNotificationSettings).where(
                UserNotificationSettings.user_id == user_id,
            )
        )
        return serialize_settings(settings) if settings else DEFAULT_NOTIFICATION_SETTINGS.copy()
    finally:
        db.close()


def get_notification_settings_by_user_ids(user_ids: set[int]) -> dict[int, dict]:
    if not user_ids:
        return {}

    db = SessionLocal()
    try:
        return {
            settings.user_id: serialize_settings(settings)
            for settings in db.scalars(
                select(UserNotificationSettings).where(
                    UserNotificationSettings.user_id.in_(user_ids),
                )
            ).all()
        }
    finally:
        db.close()


def save_user_notification_settings(user_id: int, **values: int | bool) -> dict:
    db = SessionLocal()
    try:
        settings = db.scalar(
            select(UserNotificationSettings).where(
                UserNotificationSettings.user_id == user_id,
            )
        )
        if settings is None:
            settings = UserNotificationSettings(user_id=user_id, **values)
            db.add(settings)
        else:
            for key, value in values.items():
                setattr(settings, key, value)
        db.commit()
        db.refresh(settings)
        return serialize_settings(settings)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
