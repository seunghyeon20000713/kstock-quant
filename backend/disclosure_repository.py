import logging
from contextlib import contextmanager
from datetime import date, datetime

from sqlalchemy import func, select

from database import SessionLocal
from models import Disclosure, DisclosureSyncRun, DisclosureSyncState


DISCLOSURE_SOURCE = "opendart"
DISCLOSURE_LOCK_ID = 4_209_001

logger = logging.getLogger(__name__)


def get_disclosure_sync_start_date(initial_lookback_days: int = 7) -> date:
    db = SessionLocal()

    try:
        state = db.get(DisclosureSyncState, DISCLOSURE_SOURCE)
        if state is not None and state.last_received_at is not None:
            return state.last_received_at
        return date.today().fromordinal(date.today().toordinal() - initial_lookback_days)
    finally:
        db.close()


@contextmanager
def disclosure_sync_lock():
    """Acquire a session-level PostgreSQL advisory lock for one sync run."""
    db = SessionLocal()
    acquired = False

    try:
        if db.bind.dialect.name != "postgresql":
            # SQLite is only used by isolated tests and has no advisory locks.
            yield True
            return

        acquired = bool(
            db.scalar(select(func.pg_try_advisory_lock(DISCLOSURE_LOCK_ID)))
        )
        db.commit()
        yield acquired
    finally:
        if acquired:
            try:
                db.scalar(select(func.pg_advisory_unlock(DISCLOSURE_LOCK_ID)))
                db.commit()
            except Exception:
                db.rollback()
                logger.exception("OpenDART 공시 advisory lock 해제 실패")
        db.close()


def save_disclosures_and_update_state(
    disclosures: list[dict],
    *,
    started_at: datetime | None = None,
) -> int:
    """Persist new disclosures and the successful cursor in one transaction."""
    db = SessionLocal()

    try:
        parsed_disclosures = [
            {
                "company": item["company"],
                "stock_code": item.get("stock_code") or None,
                "receipt_no": item.get("receipt_no") or None,
                "report_name": item["report_name"],
                "received_at": datetime.strptime(item["received_at"], "%Y%m%d").date(),
            }
            for item in disclosures
        ]
        saved_count = 0
        with db.begin():
            receipt_numbers = {
                item["receipt_no"]
                for item in parsed_disclosures
                if item["receipt_no"] is not None
            }
            existing_receipt_numbers = set()
            if receipt_numbers:
                existing_receipt_numbers = set(
                    db.scalars(
                        select(Disclosure.receipt_no).where(
                            Disclosure.receipt_no.in_(receipt_numbers)
                        )
                    ).all()
                )

            seen_receipt_numbers = set(existing_receipt_numbers)
            for item in parsed_disclosures:
                receipt_no = item["receipt_no"]
                if receipt_no is not None and receipt_no in seen_receipt_numbers:
                    continue

                # Older rows may not have a receipt number. Keep their legacy
                # duplicate check until all historical rows have a cursor.
                if item["receipt_no"] is None:
                    existing_id = db.scalar(
                        select(Disclosure.id).where(
                            Disclosure.company == item["company"],
                            Disclosure.report_name == item["report_name"],
                            Disclosure.received_at == item["received_at"],
                        )
                    )
                    if existing_id is not None:
                        continue

                db.add(Disclosure(**item))
                if receipt_no is not None:
                    seen_receipt_numbers.add(receipt_no)
                saved_count += 1

            newest = max(
                parsed_disclosures,
                key=lambda item: (item["received_at"], item["receipt_no"] or ""),
                default=None,
            )
            state = db.get(DisclosureSyncState, DISCLOSURE_SOURCE)
            if state is None:
                state = DisclosureSyncState(
                    source=DISCLOSURE_SOURCE,
                    last_success_at=datetime.now(),
                    last_received_at=newest["received_at"] if newest else None,
                    last_receipt_no=newest["receipt_no"] if newest else None,
                )
                db.add(state)
            else:
                state.last_success_at = datetime.now()
                if newest is not None:
                    state.last_received_at = newest["received_at"]
                    state.last_receipt_no = newest["receipt_no"]

            db.add(
                DisclosureSyncRun(
                    started_at=started_at or datetime.now(),
                    finished_at=datetime.now(),
                    status="success",
                    error_summary=None,
                )
            )

        return saved_count
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def record_failed_disclosure_sync_run(
    *,
    started_at: datetime,
    error_summary: str,
) -> None:
    """Persist failure metadata without changing disclosures or their cursor."""
    db = SessionLocal()

    try:
        with db.begin():
            db.add(
                DisclosureSyncRun(
                    started_at=started_at,
                    finished_at=datetime.now(),
                    status="failed",
                    error_summary=error_summary,
                )
            )
    finally:
        db.close()


def save_disclosures(disclosures: list[dict]) -> int:
    """Backward-compatible write entry point without sync cursor updates."""
    db = SessionLocal()

    try:
        saved_count = 0
        with db.begin():
            for item in disclosures:
                received_at = datetime.strptime(item["received_at"], "%Y%m%d").date()
                existing_id = db.scalar(
                    select(Disclosure.id).where(
                        Disclosure.company == item["company"],
                        Disclosure.report_name == item["report_name"],
                        Disclosure.received_at == received_at,
                    )
                )
                if existing_id is not None:
                    continue
                db.add(
                    Disclosure(
                        company=item["company"],
                        stock_code=item.get("stock_code") or None,
                        receipt_no=item.get("receipt_no") or None,
                        report_name=item["report_name"],
                        received_at=received_at,
                    )
                )
                saved_count += 1
        return saved_count
    finally:
        db.close()


def get_saved_disclosures(limit: int = 20) -> list[dict]:
    db = SessionLocal()

    try:
        records = db.scalars(
            select(Disclosure)
            .order_by(Disclosure.received_at.desc(), Disclosure.id.desc())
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


def get_saved_disclosures_by_stock_code(
    stock_code: str,
    limit: int = 10,
) -> list[dict]:
    """Return only already-persisted disclosures for one stock."""
    db = SessionLocal()

    try:
        records = db.scalars(
            select(Disclosure)
            .where(Disclosure.stock_code == stock_code)
            .order_by(Disclosure.received_at.desc(), Disclosure.id.desc())
            .limit(limit)
        ).all()

        return [
            {
                "company": record.company,
                "stock_code": record.stock_code,
                "report_name": record.report_name,
                "received_at": record.received_at.strftime("%Y%m%d"),
                "receipt_no": record.receipt_no,
            }
            for record in records
        ]
    finally:
        db.close()
