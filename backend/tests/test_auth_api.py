from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException, Response
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from auth_service import (
    AUTH_COOKIE_NAME,
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    get_jwt_secret_key,
    hash_password,
    verify_password,
)
from auth_dependencies import get_current_user
import main
from email_auth_service import VERIFY_EMAIL, issue_email_token
from main import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    change_password,
    login_user,
    logout_all_devices,
    register_user,
)
from database import SessionLocal
from models import AuthToken, DevelopmentEmailOutbox, LoginFailure, User


def unauthenticated_request() -> Request:
    return Request({"type": "http", "headers": [], "method": "GET", "path": "/"})


def request_from_ip(client_ip: str) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [],
            "method": "POST",
            "path": "/api/v1/auth/login",
            "client": (client_ip, 12345),
        }
    )


def request_with_token(token: str) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(b"cookie", f"{AUTH_COOKIE_NAME}={token}".encode())],
            "method": "GET",
            "path": "/api/v1/auth/me",
        }
    )


def get_test_user(email: str) -> User:
    db = SessionLocal()
    try:
        return db.query(User).filter_by(email=email).one()
    finally:
        db.close()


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


def test_register_duplicate_email_returns_conflict(monkeypatch):
    payload = RegisterRequest(
        email="duplicate@example.com",
        password="safe-test-password",
    )

    assert register_user(payload)["email"] == "duplicate@example.com"

    with pytest.raises(HTTPException) as error:
        register_user(payload)
    assert error.value.status_code == 409

    monkeypatch.setattr(main, "get_user_by_email", lambda email: None)
    monkeypatch.setattr(
        main,
        "create_user",
        lambda **kwargs: (_ for _ in ()).throw(
            IntegrityError("INSERT", {}, RuntimeError("duplicate"))
        ),
    )
    with pytest.raises(HTTPException) as error:
        register_user(payload)
    assert error.value.status_code == 409
    assert error.value.detail == "이미 가입된 이메일입니다."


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
        request_from_ip("203.0.113.10"),
    )

    assert success["user"]["email"] == str(payload.email)
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "access_token" not in success

    with pytest.raises(HTTPException) as error:
        login_user(
            LoginRequest(email=payload.email, password="wrong-password"),
            Response(),
            request_from_ip("203.0.113.10"),
        )
    assert error.value.status_code == 401


def test_five_login_failures_lock_the_email_and_ip_combination():
    payload = RegisterRequest(
        email="locked@example.com",
        password="safe-test-password",
    )
    register_user(payload)
    client_request = request_from_ip("203.0.113.20")

    for _ in range(5):
        with pytest.raises(HTTPException) as error:
            login_user(
                LoginRequest(email=payload.email, password="wrong-password"),
                Response(),
                client_request,
            )
        assert error.value.status_code == 401

    with pytest.raises(HTTPException) as error:
        login_user(
            LoginRequest(email=payload.email, password=payload.password),
            Response(),
            client_request,
        )
    assert error.value.status_code == 429


def test_successful_login_clears_failure_state_for_same_email_and_ip():
    payload = RegisterRequest(
        email="reset@example.com",
        password="safe-test-password",
    )
    register_user(payload)
    client_request = request_from_ip("203.0.113.30")

    for _ in range(2):
        with pytest.raises(HTTPException):
            login_user(
                LoginRequest(email=payload.email, password="wrong-password"),
                Response(),
                client_request,
            )

    login_user(
        LoginRequest(email=payload.email, password=payload.password),
        Response(),
        client_request,
    )

    db = SessionLocal()
    try:
        failure = db.query(LoginFailure).one()
        assert failure.email == "reset@example.com"
        assert failure.client_ip == "203.0.113.30"
        assert failure.failure_count == 0
        assert failure.locked_until is None
    finally:
        db.close()


def test_favorites_requires_authentication():
    with pytest.raises(HTTPException) as error:
        get_current_user(unauthenticated_request(), None)
    assert error.value.status_code == 401


def test_password_change_invalidates_previous_jwt_and_sets_new_cookie():
    payload = RegisterRequest(
        email="password-change@example.com",
        password="safe-test-password",
    )
    registered = register_user(payload)
    user = get_test_user(registered["email"])
    previous_token = create_access_token(user.id, user.email, user.session_version)

    response = Response()
    result = change_password(
        ChangePasswordRequest(
            current_password="safe-test-password",
            new_password="new-safe-test-password",
        ),
        response,
        user,
    )

    assert result["message"] == "비밀번호가 변경되었습니다."
    assert "HttpOnly" in response.headers["set-cookie"]
    with pytest.raises(HTTPException) as error:
        get_current_user(request_with_token(previous_token), None)
    assert error.value.status_code == 401

    updated_user = get_test_user(registered["email"])
    assert verify_password("new-safe-test-password", updated_user.password_hash)
    assert updated_user.session_version == user.session_version + 1


def test_logout_all_devices_invalidates_existing_jwt():
    payload = RegisterRequest(
        email="logout-all@example.com",
        password="safe-test-password",
    )
    registered = register_user(payload)
    user = get_test_user(registered["email"])
    previous_token = create_access_token(user.id, user.email, user.session_version)

    response = Response()
    logout_all_devices(response, user)

    assert "Max-Age=0" in response.headers["set-cookie"]
    with pytest.raises(HTTPException) as error:
        get_current_user(request_with_token(previous_token), None)
    assert error.value.status_code == 401


def test_verification_token_is_hashed_expires_and_is_single_use():
    payload = RegisterRequest(email="verify@example.com", password="safe-test-password")
    register_user(payload)
    db = SessionLocal()
    try:
        token_record = db.query(AuthToken).one()
        outbox = db.query(DevelopmentEmailOutbox).one()
        token = outbox.body.split("token=", 1)[1]
        assert token_record.token_hash != token
    finally:
        db.close()

    assert main.verify_email(main.TokenRequest(token=token))["message"] == "이메일 인증이 완료되었습니다."
    with pytest.raises(HTTPException):
        main.verify_email(main.TokenRequest(token=token))

    issue_email_token(get_test_user("verify@example.com"), VERIFY_EMAIL)
    db = SessionLocal()
    try:
        expired = db.query(AuthToken).order_by(AuthToken.id.desc()).first()
        expired.expires_at = datetime.now() - timedelta(seconds=1)
        db.commit()
        expired_token = db.query(DevelopmentEmailOutbox).order_by(DevelopmentEmailOutbox.id.desc()).first().body.split("token=", 1)[1]
    finally:
        db.close()
    with pytest.raises(HTTPException):
        main.verify_email(main.TokenRequest(token=expired_token))


def test_password_reset_hides_account_existence_and_invalidates_sessions():
    payload = RegisterRequest(email="reset-flow@example.com", password="safe-test-password")
    register_user(payload)
    known = main.request_password_reset(main.PasswordResetRequest(email=payload.email))
    unknown = main.request_password_reset(main.PasswordResetRequest(email="unknown@example.com"))
    assert known == unknown

    db = SessionLocal()
    try:
        user = db.query(User).filter_by(email=str(payload.email)).one()
        previous_token = create_access_token(user.id, user.email, user.session_version)
        outbox = db.query(DevelopmentEmailOutbox).order_by(DevelopmentEmailOutbox.id.desc()).first()
        reset_token = outbox.body.split("token=", 1)[1]
    finally:
        db.close()

    main.confirm_password_reset(main.PasswordResetConfirmRequest(token=reset_token, new_password="changed-password"))
    with pytest.raises(HTTPException):
        get_current_user(request_with_token(previous_token), None)
