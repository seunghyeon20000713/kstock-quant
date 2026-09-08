from sqlalchemy import select

from database import SessionLocal
from models import Stock, UserFavorite


def get_user_favorites(user_id: int) -> list[dict]:
    db = SessionLocal()

    try:
        records = db.execute(
            select(UserFavorite, Stock.company)
            .join(
                Stock,
                Stock.stock_code == UserFavorite.stock_code,
            )
            .where(UserFavorite.user_id == user_id)
            .order_by(UserFavorite.created_at.desc())
        ).all()

        return [
            {
                "stock_code": favorite.stock_code,
                "company": company,
                "created_at": favorite.created_at.isoformat(),
            }
            for favorite, company in records
        ]

    finally:
        db.close()


def add_user_favorite(
    user_id: int,
    stock_code: str,
) -> bool | None:
    db = SessionLocal()

    try:
        stock = db.scalar(
            select(Stock).where(
                Stock.stock_code == stock_code,
            )
        )

        if stock is None:
            return None

        existing = db.scalar(
            select(UserFavorite).where(
                UserFavorite.user_id == user_id,
                UserFavorite.stock_code == stock_code,
            )
        )

        if existing is not None:
            return False

        db.add(
            UserFavorite(
                user_id=user_id,
                stock_code=stock_code,
            )
        )
        db.commit()

        return True

    finally:
        db.close()


def remove_user_favorite(
    user_id: int,
    stock_code: str,
) -> bool:
    db = SessionLocal()

    try:
        favorite = db.scalar(
            select(UserFavorite).where(
                UserFavorite.user_id == user_id,
                UserFavorite.stock_code == stock_code,
            )
        )

        if favorite is None:
            return False

        db.delete(favorite)
        db.commit()

        return True

    finally:
        db.close()