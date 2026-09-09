import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from starlette.requests import Request

from main import RegisterRequest, register_user
from auth_dependencies import get_current_user
from saved_screen_router import (
    SavedScreenRequest,
    get_saved_screens,
    remove_screen,
    save_screen,
)
from user_repository import get_user_by_email


def _user(email: str):
    registered = register_user(RegisterRequest(email=email, password="safe-test-password"))
    user = get_user_by_email(registered["email"])
    assert user is not None
    return user


def _request(name: str, **filters) -> SavedScreenRequest:
    return SavedScreenRequest(
        name=name,
        filters={
            "q": "삼성전자",
            "grade": "우수",
            "risk": "has_warning",
            "min_score": 70,
            "change": "up",
            "favorites_only": True,
            "sort_mode": "quality",
            "sort_direction": "desc",
            "use_personal_strategy": True,
            **filters,
        },
    )


def test_saved_screen_crud_and_user_isolation():
    first_user = _user("screens-first@example.com")
    second_user = _user("screens-second@example.com")

    saved = save_screen(_request("상승 우수"), first_user)
    assert saved["name"] == "상승 우수"
    assert saved["filters"]["change"] == "up"
    assert get_saved_screens(first_user)["total_count"] == 1
    assert get_saved_screens(second_user) == {"total_count": 0, "saved_screens": []}

    with pytest.raises(HTTPException) as error:
        remove_screen(saved["id"], second_user)
    assert error.value.status_code == 404
    assert remove_screen(saved["id"], first_user) == {"id": saved["id"], "deleted": True}
    assert get_saved_screens(first_user)["total_count"] == 0


def test_saved_screen_rejects_duplicate_names_and_limit_of_ten():
    user = _user("screens-limit@example.com")
    save_screen(_request("중복 조건"), user)
    with pytest.raises(HTTPException) as error:
        save_screen(_request("중복 조건"), user)
    assert error.value.status_code == 409

    for index in range(1, 10):
        save_screen(_request(f"조건 {index}"), user)
    with pytest.raises(HTTPException) as error:
        save_screen(_request("열한 번째"), user)
    assert error.value.status_code == 400


def test_saved_screen_validates_name_and_filter_types_and_ranges():
    with pytest.raises(ValidationError):
        _request("   ")
    with pytest.raises(ValidationError):
        _request("잘못된 점수", min_score=101)
    with pytest.raises(ValidationError):
        _request("잘못된 정렬", sort_mode="unknown")


def test_saved_screens_endpoint_requires_authentication():
    request = Request({"type": "http", "headers": [], "method": "GET", "path": "/"})
    with pytest.raises(HTTPException) as error:
        get_current_user(request, None)
    assert error.value.status_code == 401
