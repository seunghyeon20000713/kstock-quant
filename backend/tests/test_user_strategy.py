import pytest
from fastapi import HTTPException

from main import RegisterRequest, register_user
from strategy_router import (
    RankingStrategyRequest,
    get_ranking_strategy,
    update_ranking_strategy,
)
from user_repository import get_user_by_email


def test_user_ranking_strategy_returns_equal_default_and_persists_update():
    registered = register_user(
        RegisterRequest(email="strategy@example.com", password="safe-test-password")
    )
    user = get_user_by_email(registered["email"])
    assert user is not None

    default = get_ranking_strategy(user)
    assert default["quality_weight"] == pytest.approx(1 / 3)
    assert default["value_weight"] == pytest.approx(1 / 3)
    assert default["momentum_weight"] == pytest.approx(1 / 3)

    saved = update_ranking_strategy(
        RankingStrategyRequest(
            quality_weight=0.5,
            value_weight=0.3,
            momentum_weight=0.2,
        ),
        user,
    )
    assert saved == {
        "quality_weight": 0.5,
        "value_weight": 0.3,
        "momentum_weight": 0.2,
    }
    assert get_ranking_strategy(user) == saved


def test_user_ranking_strategy_rejects_weights_that_do_not_total_one():
    registered = register_user(
        RegisterRequest(email="invalid-strategy@example.com", password="safe-test-password")
    )
    user = get_user_by_email(registered["email"])
    assert user is not None

    with pytest.raises(HTTPException) as error:
        update_ranking_strategy(
            RankingStrategyRequest(
                quality_weight=0.5,
                value_weight=0.3,
                momentum_weight=0.1,
            ),
            user,
        )
    assert error.value.status_code == 422
