from datetime import date, datetime
from types import SimpleNamespace

import notification_router
from database import SessionLocal
from models import (
    MetricSyncRun,
    RankingSnapshot,
    Stock,
    User,
    UserFavorite,
)
from notification_repository import get_unread_notification_count, get_user_notifications
from notification_service import create_ranking_change_notifications


def add_successful_run(db, snapshot_date: date) -> MetricSyncRun:
    run = MetricSyncRun(
        started_at=datetime.combine(snapshot_date, datetime.min.time()),
        finished_at=datetime.combine(snapshot_date, datetime.max.time()),
        krx_market_date=snapshot_date,
        target_count=2,
        success_count=2,
        failure_count=0,
        status="success",
        error_summary=None,
    )
    db.add(run)
    db.flush()
    return run


def add_snapshot(db, run, stock_code: str, rank: int, score: float) -> None:
    db.add(
        RankingSnapshot(
            metric_sync_run_id=run.id,
            snapshot_date=run.krx_market_date,
            stock_code=stock_code,
            rank=rank,
            total_score=score,
            quality_score=score,
            value_score=score,
            momentum_score=score,
        )
    )


def add_user(db, email: str) -> User:
    user = User(email=email, password_hash="test-password-hash")
    db.add(user)
    db.flush()
    return user


def seed_stocks(db) -> None:
    db.add_all(
        [
            Stock(stock_code="000001", corp_code="00000001", company="상승회사"),
            Stock(stock_code="000002", corp_code="00000002", company="하락회사"),
        ]
    )


def test_ranking_alerts_create_rise_fall_and_remain_idempotent():
    db = SessionLocal()
    try:
        seed_stocks(db)
        user = add_user(db, "alert@example.com")
        db.add_all(
            [
                UserFavorite(user_id=user.id, stock_code="000001"),
                UserFavorite(user_id=user.id, stock_code="000002"),
            ]
        )
        previous_run = add_successful_run(db, date(2026, 1, 2))
        add_snapshot(db, previous_run, "000001", rank=10, score=50.0)
        add_snapshot(db, previous_run, "000002", rank=2, score=70.0)
        current_run = add_successful_run(db, date(2026, 1, 3))
        add_snapshot(db, current_run, "000001", rank=4, score=61.0)
        add_snapshot(db, current_run, "000002", rank=8, score=55.0)
        db.commit()
        current_run_id = current_run.id
        user_id = user.id
    finally:
        db.close()

    assert create_ranking_change_notifications(current_run_id) == 4
    assert create_ranking_change_notifications(current_run_id) == 0

    notifications = get_user_notifications(user_id)
    assert {notification["notification_type"] for notification in notifications} == {
        "rank_up",
        "score_up",
        "rank_down",
        "score_down",
    }


def test_first_successful_snapshot_does_not_create_alerts():
    db = SessionLocal()
    try:
        seed_stocks(db)
        user = add_user(db, "first@example.com")
        db.add(UserFavorite(user_id=user.id, stock_code="000001"))
        run = add_successful_run(db, date(2026, 1, 2))
        add_snapshot(db, run, "000001", rank=1, score=80.0)
        db.commit()
        run_id = run.id
        user_id = user.id
    finally:
        db.close()

    assert create_ranking_change_notifications(run_id) == 0
    assert get_user_notifications(user_id) == []


def test_notification_api_read_state_is_isolated_per_user():
    db = SessionLocal()
    try:
        seed_stocks(db)
        first_user = add_user(db, "first-user@example.com")
        second_user = add_user(db, "second-user@example.com")
        db.add_all(
            [
                UserFavorite(user_id=first_user.id, stock_code="000001"),
                UserFavorite(user_id=second_user.id, stock_code="000001"),
            ]
        )
        previous_run = add_successful_run(db, date(2026, 1, 2))
        add_snapshot(db, previous_run, "000001", rank=8, score=40.0)
        current_run = add_successful_run(db, date(2026, 1, 3))
        add_snapshot(db, current_run, "000001", rank=2, score=55.0)
        db.commit()
        current_run_id = current_run.id
        first_user_id = first_user.id
        second_user_id = second_user.id
    finally:
        db.close()

    assert create_ranking_change_notifications(current_run_id) == 4

    first_user = SimpleNamespace(id=first_user_id)
    second_user = SimpleNamespace(id=second_user_id)
    first_payload = notification_router.list_notifications(first_user)
    second_payload = notification_router.list_notifications(second_user)
    assert first_payload["total_count"] == 2
    assert second_payload["total_count"] == 2
    first_notification_id = first_payload["notifications"][0]["id"]
    second_notification_id = second_payload["notifications"][0]["id"]

    assert notification_router.read_notification(first_notification_id, first_user) == {
        "id": first_notification_id,
        "is_read": True,
    }
    assert get_unread_notification_count(first_user.id) == 1
    assert get_unread_notification_count(second_user.id) == 2
    assert notification_router.unread_notification_count(second_user) == {"unread_count": 2}

    # A user cannot mark another user's notification as read.
    assert not notification_router.mark_notification_read(
        first_user.id,
        second_notification_id,
    )
