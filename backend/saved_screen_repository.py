from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from database import SessionLocal
from models import SavedScreen


MAX_SAVED_SCREENS_PER_USER = 10


class SavedScreenNameConflictError(Exception):
    pass


class SavedScreenLimitError(Exception):
    pass


def serialize_saved_screen(screen: SavedScreen) -> dict:
    return {
        "id": screen.id,
        "name": screen.name,
        "filters": screen.filters,
        "created_at": screen.created_at.isoformat(),
        "updated_at": screen.updated_at.isoformat(),
    }


def list_saved_screens(user_id: int) -> list[dict]:
    db = SessionLocal()
    try:
        screens = db.scalars(
            select(SavedScreen)
            .where(SavedScreen.user_id == user_id)
            .order_by(SavedScreen.updated_at.desc(), SavedScreen.id.desc())
        ).all()
        return [serialize_saved_screen(screen) for screen in screens]
    finally:
        db.close()


def create_saved_screen(user_id: int, name: str, filters: dict) -> dict:
    db = SessionLocal()
    try:
        count = db.scalar(
            select(func.count()).select_from(SavedScreen).where(SavedScreen.user_id == user_id)
        )
        if count >= MAX_SAVED_SCREENS_PER_USER:
            raise SavedScreenLimitError
        if db.scalar(
            select(SavedScreen.id).where(
                SavedScreen.user_id == user_id,
                SavedScreen.name == name,
            )
        ) is not None:
            raise SavedScreenNameConflictError

        screen = SavedScreen(user_id=user_id, name=name, filters=filters)
        db.add(screen)
        db.commit()
        db.refresh(screen)
        return serialize_saved_screen(screen)
    except IntegrityError as error:
        db.rollback()
        raise SavedScreenNameConflictError from error
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def delete_saved_screen(user_id: int, screen_id: int) -> bool:
    db = SessionLocal()
    try:
        screen = db.scalar(
            select(SavedScreen).where(
                SavedScreen.id == screen_id,
                SavedScreen.user_id == user_id,
            )
        )
        if screen is None:
            return False
        db.delete(screen)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
