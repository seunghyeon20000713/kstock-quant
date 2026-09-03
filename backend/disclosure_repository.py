from datetime import datetime

from sqlalchemy import select

from database import SessionLocal
from models import Disclosure


def save_disclosures(disclosures: list[dict]) -> int:
    saved_count = 0
    db = SessionLocal()

    try:
        for item in disclosures:
            received_at = datetime.strptime(
                item["received_at"],
                "%Y%m%d",
            ).date()

            existing_id = db.scalar(
                select(Disclosure.id).where(
                    Disclosure.company == item["company"],
                    Disclosure.report_name == item["report_name"],
                    Disclosure.received_at == received_at,
                )
            )

            if existing_id is not None:
                continue

            disclosure = Disclosure(
                company=item["company"],
                stock_code=item["stock_code"] or None,
                report_name=item["report_name"],
                received_at=received_at,
            )

            db.add(disclosure)
            saved_count += 1

        db.commit()
        return saved_count

    finally:
        db.close()

def get_saved_disclosures(limit: int = 20) -> list[dict]:
    db = SessionLocal()

    try:
        records = db.scalars(
            select(Disclosure)
            .order_by(
                Disclosure.received_at.desc(),
                Disclosure.id.desc(),
            )
            .limit(limit)
        ).all()

        return [
            {
                "company": record.company,
                "stock_code": record.stock_code,
                "report_name": record.report_name,
                "received_at": record.received_at.strftime("%Y%m%d"),
            }
            for record in records
        ]

    finally:
        db.close()     