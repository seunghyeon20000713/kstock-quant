from sqlalchemy import select

from database import SessionLocal
from models import User


def get_user_by_id(user_id: int) -> User | None:
    db = SessionLocal()

    try:
        return db.get(User, user_id)

    finally:
        db.close()


def get_user_by_email(email: str) -> User | None:
    db = SessionLocal()

    try:
        return db.scalar(
            select(User).where(User.email == email.lower())
        )

    finally:
        db.close()


def create_user(
    email: str,
    password_hash: str,
) -> User:
    db = SessionLocal()

    try:
        user = User(
            email=email.lower(),
            password_hash=password_hash,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    finally:
        db.close()


def update_password_and_rotate_session(
    user_id: int,
    password_hash: str,
) -> User | None:
    db = SessionLocal()

    try:
        with db.begin():
            user = db.get(User, user_id)
            if user is None:
                return None
            user.password_hash = password_hash
            user.session_version += 1
        db.refresh(user)
        return user
    finally:
        db.close()


def rotate_session_version(user_id: int) -> bool:
    db = SessionLocal()

    try:
        with db.begin():
            user = db.get(User, user_id)
            if user is None:
                return False
            user.session_version += 1
        return True
    finally:
        db.close()
