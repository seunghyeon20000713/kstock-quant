from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from auth_dependencies import get_current_user
from models import User
from user_favorite_repository import (
    add_user_favorite,
    get_user_favorites,
    remove_user_favorite,
)


router = APIRouter(
    prefix="/api/v1/users/me/favorites",
    tags=["favorites"],
)


class FavoriteRequest(BaseModel):
    stock_code: str = Field(min_length=6, max_length=6)


@router.get("/")
def list_favorites(
    current_user: User = Depends(get_current_user),
):
    favorites = get_user_favorites(current_user.id)

    return {
        "total_count": len(favorites),
        "favorites": favorites,
    }


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
)
def add_favorite(
    request: FavoriteRequest,
    current_user: User = Depends(get_current_user),
):
    stock_code = request.stock_code.strip()
    created = add_user_favorite(
        current_user.id,
        stock_code,
    )

    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="존재하지 않는 종목코드입니다.",
        )

    return {
        "stock_code": stock_code,
        "created": created,
    }


@router.delete("/{stock_code}")
def delete_favorite(
    stock_code: str,
    current_user: User = Depends(get_current_user),
):
    deleted = remove_user_favorite(
        current_user.id,
        stock_code,
    )

    return {
        "stock_code": stock_code,
        "deleted": deleted,
    }