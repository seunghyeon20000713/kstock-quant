from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException, Response
from starlette.requests import Request

from auth_service import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    get_jwt_secret_key,
    hash_password,
    verify_password,
)
from auth_dependencies import get_current_user
from main import LoginRequest, RegisterRequest, login_user, register_user


def unauthenticated_request() -> Request:
    return Request({"type": "http", "headers": [], "method": "GET", "path": "/"})


def test_password_hash_verification():
    password_hash = hash_password("safe-test-password")

    assert verify_password("safe-test-password", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_jwt_creation_validation_and_expiration_rejection():
    token = create_access_token(user_id=7, email="user@example.com")
    payload = decode_access_token(token)

    assert payload["sub"] == "7"
    assert payload["email"] == "user@example.com"

    expired_token = jwt.encode(
        {
            "sub": "7",
            "email": "user@example.com",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        get_jwt_secret_key(),
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)


def test_register_duplicate_email_returns_conflict():
    payload = RegisterRequest(
        email="duplicate@example.com",
        password="safe-test-password",
    )

    assert register_user(payload)["email"] == "duplicate@example.com"

    with pytest.raises(HTTPException) as error:
        register_user(payload)
    assert error.value.status_code == 409


def test_login_success_sets_httponly_cookie_and_login_failure():
    payload = RegisterRequest(
        email="member@example.com",
        password="safe-test-password",
    )
    register_user(payload)

    response = Response()
    success = login_user(
        LoginRequest(email=payload.email, password=payload.password),
        response,
    )

    assert success["user"]["email"] == str(payload.email)
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "access_token" not in success

    with pytest.raises(HTTPException) as error:
        login_user(
            LoginRequest(email=payload.email, password="wrong-password"),
            Response(),
        )
    assert error.value.status_code == 401


def test_favorites_requires_authentication():
    with pytest.raises(HTTPException) as error:
        get_current_user(unauthenticated_request(), None)
    assert error.value.status_code == 401
