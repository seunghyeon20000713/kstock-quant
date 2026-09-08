from sqlalchemy import select
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Stock


def save_stocks(
    stocks: list[dict],
    db: Session | None = None,
) -> int:
    saved_count = 0
    owns_session = db is None
    session = db or SessionLocal()

    try:
        for item in stocks:
            existing = session.scalar(
                select(Stock).where(Stock.corp_code == item["corp_code"])
            )

            if existing:
                existing.stock_code = item["stock_code"]
                existing.company = item["company"]
                existing.market = item.get("market")
                continue

            session.add(
                Stock(
                    stock_code=item["stock_code"],
                    corp_code=item["corp_code"],
                    company=item["company"],
                    market=item.get("market"),
                )
            )
            saved_count += 1

        if owns_session:
            session.commit()
        return saved_count
    except Exception:
        if owns_session:
            session.rollback()
        raise
    finally:
        if owns_session:
            session.close()
