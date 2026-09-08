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