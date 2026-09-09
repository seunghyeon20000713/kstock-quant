from datetime import datetime

from sqlalchemy import desc, select

from database import SessionLocal
from models import UserNotification


NOTIFICATION_MESSAGES = {
    "rank_up": "순위가 {amount}계단 상승했습니다.",
    "rank_down": "순위가 {amount}계단 하락했습니다.",
    "score_up": "총점이 {amount:.1f}점 상승했습니다.",
    "score_down": "총점이 {amount:.1f}점 하락했습니다.",
}


def serialize_notification(notification: UserNotification) -> dict:
    rank_change = (
        notification.previous_rank - notification.current_rank
        if notification.previous_rank is not None and notification.current_rank is not None
        else None
    )
    score_change = (
        notification.current_total_score - notification.previous_total_score
        if notification.previous_total_score is not None
        and notification.current_total_score is not None
        else None
    )
    amount = abs(rank_change) if notification.notification_type.startswith("rank_") else abs(score_change or 0)

    return {
        "id": notification.id,
        "company": notification.company,
        "stock_code": notification.stock_code,
        "snapshot_date": notification.snapshot_date.isoformat(),
        "notification_type": notification.notification_type,
        "message": NOTIFICATION_MESSAGES[notification.notification_type].format(amount=amount),
        "previous_rank": notification.previous_rank,
        "current_rank": notification.current_rank,
        "previous_total_score": notification.previous_total_score,
        "current_total_score": notification.current_total_score,
        "is_read": notification.is_read,
        "created_at": notification.created_at.isoformat(),
        "read_at": notification.read_at.isoformat() if notification.read_at else None,
    }


def get_user_notifications(user_id: int, limit: int = 50) -> list[dict]:
    db = SessionLocal()
    try:
        notifications = db.scalars(
            select(UserNotification)
            .where(UserNotification.user_id == user_id)
            .order_by(
                UserNotification.is_read.asc(),
                desc(UserNotification.snapshot_date),
                desc(UserNotification.id),
            )
            .limit(limit)
        ).all()
        return [serialize_notification(notification) for notification in notifications]
    finally:
        db.close()


def get_unread_notification_count(user_id: int) -> int:
    db = SessionLocal()
    try:
        return len(
            db.scalars(
                select(UserNotification.id).where(
                    UserNotification.user_id == user_id,
                    UserNotification.is_read.is_(False),
                )
            ).all()
        )
    finally:
        db.close()


def mark_notification_read(user_id: int, notification_id: int) -> bool:
    db = SessionLocal()
    try:
        with db.begin():
            notification = db.scalar(
                select(UserNotification).where(
                    UserNotification.id == notification_id,
                    UserNotification.user_id == user_id,
                )
            )
            if notification is None:
                return False
            if not notification.is_read:
                notification.is_read = True
                notification.read_at = datetime.now()
        return True
    finally:
        db.close()
