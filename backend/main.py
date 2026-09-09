import os

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from auth_service import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    AUTH_COOKIE_NAME,
    create_access_token,
    hash_password,
    is_auth_cookie_secure,
    verify_password,
)
from auth_dependencies import get_current_user
from email_auth_service import RESET_PASSWORD, VERIFY_EMAIL, consume_email_token, issue_email_token
from email_service import get_latest_development_outbox
from data_status_service import get_data_status
from readiness_service import get_readiness_status
from disclosure_repository import (
    get_saved_disclosures,
    get_saved_disclosures_by_stock_code,
)
from ranking_service import get_latest_rankings, get_ranking_detail
from ranking_snapshot_repository import get_ranking_history
from login_failure_repository import (
    clear_login_failures,
    is_login_locked,
    record_failed_login,
)
from user_repository import (
    create_user,
    get_user_by_email,
    rotate_session_version,
    update_password_and_rotate_session,
)
from favorite_router import router as favorite_router
from notification_router import router as notification_router
from strategy_router import router as strategy_router
from saved_screen_router import router as saved_screen_router
from models import User

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


app = FastAPI(title="K-Stock Quant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(favorite_router)
app.include_router(notification_router)
app.include_router(strategy_router)
app.include_router(saved_screen_router)
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class TokenRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(TokenRequest):
    new_password: str = Field(min_length=8, max_length=128)

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "message": "K-Stock Quant API is running",
    }


@app.get("/health/live")
def live_check():
    return {"status": "live"}


@app.get("/health/ready")
def ready_check(response: Response):
    readiness = get_readiness_status()
    if not readiness["ready"]:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return readiness


@app.post(
    "/api/v1/auth/register",
    status_code=status.HTTP_201_CREATED,
)
def register_user(request: RegisterRequest):
    email = str(request.email).lower()

    if get_user_by_email(email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 가입된 이메일입니다.",
        )

    try:
        user = create_user(
            email=email,
            password_hash=hash_password(request.password),
        )
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 가입된 이메일입니다.",
        )

    issue_email_token(user, VERIFY_EMAIL)

    return {
        "id": user.id,
        "email": user.email,
        "email_verified": False,
        "message": "회원가입이 완료되었습니다.",
    }

def get_client_ip(request: Request) -> str:
    return request.client.host if request.client is not None else "unknown"


def set_auth_cookie(response: Response, user: User) -> None:
    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        session_version=user.session_version,
    )
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=is_auth_cookie_secure(),
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


@app.post("/api/v1/auth/login")
def login_user(request: LoginRequest, response: Response, client_request: Request):
    email = str(request.email).lower()
    client_ip = get_client_ip(client_request)

    if is_login_locked(email, client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="로그인 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요.",
        )

    user = get_user_by_email(email)

    if (
        user is None
        or not user.is_active
        or not verify_password(
            request.password,
            user.password_hash,
        )
    ):
        record_failed_login(email, client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="이메일 또는 비밀번호가 올바르지 않습니다.",
        )

    clear_login_failures(email, client_ip)

    set_auth_cookie(response, user)

    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "email_verified": user.email_verified_at is not None,
        },
    }


@app.get("/api/v1/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "email_verified": current_user.email_verified_at is not None,
    }


@app.post("/api/v1/auth/verify-email/resend", status_code=status.HTTP_202_ACCEPTED)
def resend_verification(current_user: User = Depends(get_current_user)):
    if current_user.email_verified_at is None:
        issue_email_token(current_user, VERIFY_EMAIL)
    return {"message": "인증 이메일을 보냈습니다. 개발 환경에서는 outbox에 기록됩니다."}


@app.post("/api/v1/auth/verify-email")
def verify_email(request: TokenRequest):
    if not consume_email_token(request.token, VERIFY_EMAIL):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="유효하지 않거나 만료된 인증 링크입니다.")
    return {"message": "이메일 인증이 완료되었습니다."}


@app.post("/api/v1/auth/password-reset/request", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(request: PasswordResetRequest):
    user = get_user_by_email(str(request.email).lower())
    if user is not None and user.is_active:
        issue_email_token(user, RESET_PASSWORD)
    return {"message": "입력한 이메일로 재설정 안내를 보냈습니다."}


@app.post("/api/v1/auth/password-reset/confirm")
def confirm_password_reset(request: PasswordResetConfirmRequest):
    if not consume_email_token(request.token, RESET_PASSWORD, hash_password(request.new_password)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="유효하지 않거나 만료된 재설정 링크입니다.")
    return {"message": "비밀번호가 재설정되었습니다. 새 비밀번호로 로그인해 주세요."}


@app.get("/api/v1/test/outbox/latest")
def test_outbox_latest(email: EmailStr):
    if os.getenv("KSTOCK_E2E") != "1":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    message = get_latest_development_outbox(str(email).lower())
    if message is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return {"recipient": message.recipient, "subject": message.subject, "body": message.body, "created_at": message.created_at.isoformat()}


@app.post("/api/v1/auth/change-password")
def change_password(
    request: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
):
    if not verify_password(request.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="현재 비밀번호가 올바르지 않습니다.",
        )

    updated_user = update_password_and_rotate_session(
        current_user.id,
        hash_password(request.new_password),
    )
    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="사용자 계정을 찾을 수 없습니다.",
        )

    set_auth_cookie(response, updated_user)
    return {"message": "비밀번호가 변경되었습니다."}


@app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_user(response: Response):
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=is_auth_cookie_secure(),
        samesite="lax",
    )


@app.post("/api/v1/auth/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all_devices(
    response: Response,
    current_user: User = Depends(get_current_user),
):
    rotate_session_version(current_user.id)
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=is_auth_cookie_secure(),
        samesite="lax",
    )
@app.get("/api/v1/disclosures")
def recent_disclosures():
    disclosures = get_saved_disclosures()

    return {
        "total_count": len(disclosures),
        "disclosures": disclosures,
    }


@app.get("/api/v1/system/data-status")
def data_status():
    return get_data_status()


@app.get("/api/v1/disclosures/stored")
def stored_disclosures():
    disclosures = get_saved_disclosures()

    return {
        "total_count": len(disclosures),
        "disclosures": disclosures,
    }


@app.get("/api/v1/stocks/{stock_code}/disclosures")
def stock_disclosures(stock_code: str):
    disclosures = get_saved_disclosures_by_stock_code(stock_code, limit=10)

    return {
        "stock_code": stock_code,
        "count": len(disclosures),
        "disclosures": disclosures,
    }


@app.get("/api/v1/rankings")
def rankings():
    ranking_data = get_latest_rankings()

    return {
        "total_count": len(ranking_data),
        "rankings": ranking_data,
    }


@app.get("/api/v1/rankings/{stock_code}/history")
def ranking_history(stock_code: str):
    history = get_ranking_history(stock_code)

    return {
        "stock_code": stock_code,
        "history_count": len(history),
        "history": history,
    }


@app.get("/api/v1/rankings/{stock_code}")
def ranking_detail(stock_code: str):
    ranking = get_ranking_detail(stock_code)

    if ranking is None:
        return {
            "detail": "해당 종목의 최신 랭킹 데이터가 없습니다."
        }

    return ranking
