from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from auth_dependencies import get_current_user
from models import User
from saved_screen_repository import (
    SavedScreenLimitError,
    SavedScreenNameConflictError,
    create_saved_screen,
    delete_saved_screen,
    list_saved_screens,
)


router = APIRouter(prefix="/api/v1/users/me/saved-screens", tags=["saved-screens"])


class SavedScreenFilters(BaseModel):
    q: str = Field(default="", max_length=120)
    grade: Literal["all", "우수", "양호", "관찰", "주의"] = "all"
    risk: Literal["all", "has_warning", "no_warning"] = "all"
    min_score: float = Field(default=0, ge=0, le=100)
    change: Literal["all", "up", "down", "new"] = "all"
    favorites_only: bool = False
    sort_mode: Literal["total", "quality", "value", "momentum"] = "total"
    sort_direction: Literal["asc", "desc"] = "desc"
    use_personal_strategy: bool = True

    @field_validator("q")
    @classmethod
    def normalize_search_term(cls, value: str) -> str:
        return value.strip()


class SavedScreenRequest(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    filters: SavedScreenFilters

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("저장 조건 이름은 공백만 사용할 수 없습니다.")
        return normalized


@router.get("/")
def get_saved_screens(current_user: User = Depends(get_current_user)):
    saved_screens = list_saved_screens(current_user.id)
    return {"total_count": len(saved_screens), "saved_screens": saved_screens}


@router.post("/", status_code=status.HTTP_201_CREATED)
def save_screen(
    request: SavedScreenRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        return create_saved_screen(
            current_user.id,
            request.name,
            request.filters.model_dump(),
        )
    except SavedScreenNameConflictError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="같은 이름의 저장 조건이 이미 있습니다.",
        ) from error
    except SavedScreenLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="저장된 조건은 사용자당 최대 10개까지 만들 수 있습니다.",
        ) from error


@router.delete("/{screen_id}")
def remove_screen(
    screen_id: int,
    current_user: User = Depends(get_current_user),
):
    if not delete_saved_screen(current_user.id, screen_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="저장 조건을 찾을 수 없습니다.")
    return {"id": screen_id, "deleted": True}
