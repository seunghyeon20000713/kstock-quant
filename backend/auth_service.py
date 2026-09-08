import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if not os.getenv("JWT_SECRET_KEY"):
    load_dotenv(PROJECT_ROOT / ".env")

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
AUTH_COOKIE_NAME = "kstock_access_token"

password_hasher = PasswordHash.recommended()


def is_auth_cookie_secure() -> bool:
    """Allow HTTPS-only cookies in production while keeping localhost usable."""
    return os.getenv("AUTH_COOKIE_SECURE", "false").lower() in {
        "1",
        "true",
        "yes",
    }


def get_jwt_secret_key() -> str:
    secret_key = os.getenv("JWT_SECRET_KEY")

    if not secret_key or len(secret_key) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY를 .env에 32자 이상으로 설정해야 합니다."
        )

    return secret_key


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:
    return password_hasher.verify(plain_password, password_hash)


def create_access_token(
    user_id: int,
    email: str,
    session_version: int = 1,
) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES,
    )

    payload = {
        "sub": str(user_id),
        "email": email,
        "sv": session_version,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        get_jwt_secret_key(),
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        get_jwt_secret_key(),
        algorithms=[JWT_ALGORITHM],
    )
