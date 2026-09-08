import math

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from auth_dependencies import get_current_user
from models import User
from user_strategy_repository import (
    get_user_ranking_strategy,
    save_user_ranking_strategy,
)


router = APIRouter(
    prefix="/api/v1/users/me/strategy",
    tags=["strategy"],
)


class RankingStrategyRequest(BaseModel):
    quality_weight: float = Field(ge=0, le=1)
    value_weight: float = Field(ge=0, le=1)
    momentum_weight: float = Field(ge=0, le=1)


def validate_weight_total(request: RankingStrategyRequest) -> None:
    total = (
        request.quality_weight
        + request.value_weight
        + request.momentum_weight
    )
    if not math.isclose(total, 1.0, abs_tol=0.0001):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="품질·가치·모멘텀 가중치 합계는 100%여야 합니다.",
        )


@router.get("/")
def get_ranking_strategy(current_user: User = Depends(get_current_user)):
    return get_user_ranking_strategy(current_user.id)


@router.put("/")
def update_ranking_strategy(
    request: RankingStrategyRequest,
    current_user: User = Depends(get_current_user),
):
    validate_weight_total(request)
    return save_user_ranking_strategy(
        current_user.id,
        quality_weight=request.quality_weight,
        value_weight=request.value_weight,
        momentum_weight=request.momentum_weight,
    )
