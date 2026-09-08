import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth_service import AUTH_COOKIE_NAME, decode_access_token
from models import User
from user_repository import get_user_by_id


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme,
    ),
) -> User:
    try:
        token = (
            credentials.credentials
            if credentials is not None
            else request.cookies.get(AUTH_COOKIE_NAME)
        )
        if not token:
            raise ValueError("로그인 토큰이 없습니다.")
        payload = decode_access_token(
            token,
        )
        user_id = int(payload["sub"])
        session_version = int(payload["sv"])
    except (
        jwt.InvalidTokenError,
        KeyError,
        TypeError,
        ValueError,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="유효하지 않거나 만료된 로그인 토큰입니다.",
        )

    user = get_user_by_id(user_id)

    if (
        user is None
        or not user.is_active
        or session_version != user.session_version
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="사용자 계정을 찾을 수 없습니다.",
        )

    return user
