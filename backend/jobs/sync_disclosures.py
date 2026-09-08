import logging
from datetime import datetime

from dart_client import get_disclosures_since
from disclosure_repository import (
    disclosure_sync_lock,
    get_disclosure_sync_start_date,
    record_failed_disclosure_sync_run,
    save_disclosures_and_update_state,
)


logger = logging.getLogger(__name__)


def main():
    with disclosure_sync_lock() as acquired:
        if not acquired:
            logger.info("다른 Worker가 OpenDART 공시를 수집 중이므로 이번 실행을 건너뜁니다.")
            return 0

        start_date = get_disclosure_sync_start_date()
        started_at = datetime.now()
        try:
            items = get_disclosures_since(start_date)
            disclosures = [
                {
                    "company": item.get("corp_name"),
                    "stock_code": item.get("stock_code"),
                    "receipt_no": item.get("rcept_no"),
                    "report_name": item.get("report_nm"),
                    "received_at": item.get("rcept_dt"),
                }
                for item in items
            ]
            saved_count = save_disclosures_and_update_state(
                disclosures,
                started_at=started_at,
            )
        except Exception as error:
            try:
                record_failed_disclosure_sync_run(
                    started_at=started_at,
                    error_summary=str(error)[:1000],
                )
            except Exception:
                logger.exception("OpenDART 공시 실패 실행 이력 저장 실패")
            logger.exception("OpenDART 공시 수집 실패; 기존 공시와 성공 수집 상태를 유지합니다.")
            raise

        logger.info(
            "OpenDART 공시 %s건 확인, 새 공시 %s건 저장",
            len(disclosures),
            saved_count,
        )
        return saved_count


if __name__ == "__main__":
    main()
