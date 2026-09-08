from datetime import datetime, timedelta

from sqlalchemy import select

from database import SessionLocal
from models import LoginFailure


MAX_LOGIN_FAILURES = 5
LOGIN_FAILURE_WINDOW = timedelta(minutes=15)


def current_time() -> datetime:
    return datetime.now()


def is_login_locked(email: str, client_ip: str) -> bool:
    db = SessionLocal()

    try:
        failure = db.scalar(
            select(LoginFailure).where(
                LoginFailure.email == email.lower(),
                LoginFailure.client_ip == client_ip,
            )
        )
        if failure is None or failure.locked_until is None:
            return False

        now = current_time()
        if failure.locked_until > now:
            return True

        # Preserve the record while clearing an expired lock and its window.
        failure.failure_count = 0
        failure.first_failed_at = None
        failure.last_failed_at = None
        failure.locked_until = None
        db.commit()
        return False
    finally:
        db.close()


def record_failed_login(email: str, client_ip: str) -> None:
    db = SessionLocal()

    try:
        now = current_time()
        with db.begin():
            failure = db.scalar(
                select(LoginFailure)
                .where(
                    LoginFailure.email == email.lower(),
                    LoginFailure.client_ip == client_ip,
                )
                .with_for_update()
            )
            if failure is None:
                db.add(
                    LoginFailure(
                        email=email.lower(),
                        client_ip=client_ip,
                        failure_count=1,
                        first_failed_at=now,
                        last_failed_at=now,
                        locked_until=None,
                    )
                )
                return

            if (
                failure.first_failed_at is None
                or failure.first_failed_at <= now - LOGIN_FAILURE_WINDOW
            ):
                failure.failure_count = 1
                failure.first_failed_at = now
                failure.locked_until = None
            else:
                failure.failure_count += 1

            failure.last_failed_at = now
            if failure.failure_count >= MAX_LOGIN_FAILURES:
                failure.locked_until = now + LOGIN_FAILURE_WINDOW
    finally:
        db.close()


def clear_login_failures(email: str, client_ip: str) -> None:
    db = SessionLocal()

    try:
        with db.begin():
            failure = db.scalar(
                select(LoginFailure)
                .where(
                    LoginFailure.email == email.lower(),
                    LoginFailure.client_ip == client_ip,
                )
                .with_for_update()
            )
            if failure is None:
                return
            failure.failure_count = 0
            failure.first_failed_at = None
            failure.last_failed_at = None
            failure.locked_until = None
    finally:
        db.close()
