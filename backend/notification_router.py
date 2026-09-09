from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from auth_dependencies import get_current_user
from models import User
from notification_repository import (
    get_unread_notification_count,
    get_user_notifications,
    mark_notification_read,
)
from user_notification_settings_repository import (
    get_user_notification_settings,
    save_user_notification_settings,
)


router = APIRouter(prefix="/api/v1/users/me/notifications", tags=["notifications"])


class NotificationSettingsRequest(BaseModel):
    rank_change_threshold: int = Field(ge=1, le=20)
    score_change_threshold: int = Field(ge=1, le=50)
    notify_rank_up: bool
    notify_rank_down: bool
    notify_score_up: bool
    notify_score_down: bool


@router.get("/")
def list_notifications(current_user: User = Depends(get_current_user)):
    notifications = get_user_notifications(current_user.id)
    return {"total_count": len(notifications), "notifications": notifications}


@router.get("/unread-count")
def unread_notification_count(current_user: User = Depends(get_current_user)):
    return {"unread_count": get_unread_notification_count(current_user.id)}


@router.get("/settings")
def get_notification_settings(current_user: User = Depends(get_current_user)):
    return get_user_notification_settings(current_user.id)


@router.put("/settings")
def update_notification_settings(
    request: NotificationSettingsRequest,
    current_user: User = Depends(get_current_user),
):
    return save_user_notification_settings(
        current_user.id,
        **request.model_dump(),
    )


@router.post("/{notification_id}/read")
def read_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
):
    if not mark_notification_read(current_user.id, notification_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="알림을 찾을 수 없습니다.",
        )
    return {"id": notification_id, "is_read": True}
