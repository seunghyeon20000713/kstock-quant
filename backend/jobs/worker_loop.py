import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from jobs.sync_disclosures import main as sync_disclosures
from jobs.sync_sample_metrics import main as sync_metrics
from worker_heartbeat_repository import record_worker_heartbeat


KOREA_TIMEZONE = ZoneInfo("Asia/Seoul")
CHECK_INTERVAL_SECONDS = 900
METRICS_SYNC_HOUR = 18
METRICS_SYNC_MINUTE = 10
logger = logging.getLogger(__name__)


def should_sync_metrics(
    now: datetime,
    last_metrics_sync_date: str | None,
) -> bool:
    is_weekday = now.weekday() < 5
    is_after_sync_time = (
        now.hour > METRICS_SYNC_HOUR
        or (
            now.hour == METRICS_SYNC_HOUR
            and now.minute >= METRICS_SYNC_MINUTE
        )
    )

    return (
        is_weekday
        and is_after_sync_time
        and last_metrics_sync_date != now.date().isoformat()
    )


def record_heartbeat_safely(**kwargs) -> None:
    try:
        record_worker_heartbeat(**kwargs)
    except Exception:
        # A database outage must be visible in logs, but it must not crash the
        # long-running worker loop before its next scheduled retry.
        logger.exception("Worker heartbeat 저장 실패")


def run_cycle(last_metrics_sync_date: str | None) -> str | None:
    """Run one safe collection cycle and always leave the worker process alive."""
    record_heartbeat_safely()
    errors: list[str] = []

    try:
        sync_disclosures()
    except Exception as error:
        logger.exception("공시 수집 실패")
        errors.append(f"공시 수집: {error}")

    now = datetime.now(KOREA_TIMEZONE)
    if should_sync_metrics(now, last_metrics_sync_date):
        try:
            logger.info("일일 퀀트 지표 갱신 시작")
            sync_metrics()
            last_metrics_sync_date = now.date().isoformat()
            logger.info("일일 퀀트 지표 갱신 완료")
        except Exception as error:
            logger.exception("일일 퀀트 지표 갱신 실패")
            errors.append(f"재무지표 수집: {error}")

    if errors:
        record_heartbeat_safely(error_summary="; ".join(errors))
    else:
        record_heartbeat_safely(clear_error=True)
    return last_metrics_sync_date


def main(
    *,
    max_cycles: int | None = None,
    sleep_fn=time.sleep,
):
    last_metrics_sync_date = None
    cycle_count = 0
    record_heartbeat_safely(started=True)

    while max_cycles is None or cycle_count < max_cycles:
        last_metrics_sync_date = run_cycle(last_metrics_sync_date)
        cycle_count += 1
        if max_cycles is None or cycle_count < max_cycles:
            sleep_fn(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
