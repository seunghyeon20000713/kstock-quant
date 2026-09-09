from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select

from database import SessionLocal
from email_service import email_service
from models import AuthToken, User


VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"
TOKEN_TTL = timedelta(hours=1)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_email_token(user: User, purpose: str) -> None:
    token = secrets.token_urlsafe(32)
    db = SessionLocal()
    try:
        db.add(AuthToken(user_id=user.id, purpose=purpose, token_hash=_hash(token), expires_at=datetime.now() + TOKEN_TTL))
        db.commit()
    finally:
        db.close()
    if purpose == VERIFY_EMAIL:
        subject, path = "K-Stock Quant 이메일 인증", "/verify-email"
    else:
        subject, path = "K-Stock Quant 비밀번호 재설정", "/reset-password"
    email_service.send(user.email, subject, f"{path}?token={token}")


def consume_email_token(token: str, purpose: str, new_password_hash: str | None = None) -> bool:
    db = SessionLocal()
    try:
        with db.begin():
            record = db.scalar(select(AuthToken).where(AuthToken.token_hash == _hash(token)).with_for_update())
            now = datetime.now()
            if record is None or record.purpose != purpose or record.used_at is not None or record.expires_at < now:
                return False
            user = db.get(User, record.user_id)
            if user is None:
                return False
            record.used_at = now
            if purpose == VERIFY_EMAIL:
                user.email_verified_at = now
            elif purpose == RESET_PASSWORD and new_password_hash is not None:
                user.password_hash = new_password_hash
                user.session_version += 1
            else:
                return False
        return True
    finally:
        db.close()
