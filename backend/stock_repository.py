from sqlalchemy import select

from database import SessionLocal
from models import Stock


def save_stocks(stocks: list[dict]) -> int:
    saved_count = 0
    db = SessionLocal()

    try:
        for item in stocks:
            existing = db.scalar(
                select(Stock).where(Stock.corp_code == item["corp_code"])
            )

            if existing:
                existing.stock_code = item["stock_code"]
                existing.company = item["company"]
                existing.market = item.get("market")
                continue

            db.add(
                Stock(
                    stock_code=item["stock_code"],
                    corp_code=item["corp_code"],
                    company=item["company"],
                    market=item.get("market"),
                )
            )
            saved_count += 1

        db.commit()
        return saved_count

    finally:
        db.close()