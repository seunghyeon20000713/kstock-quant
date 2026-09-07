import time
from datetime import datetime
from zoneinfo import ZoneInfo

from jobs.sync_disclosures import main as sync_disclosures
from jobs.sync_sample_metrics import main as sync_metrics


KOREA_TIMEZONE = ZoneInfo("Asia/Seoul")
CHECK_INTERVAL_SECONDS = 900
METRICS_SYNC_HOUR = 18
METRICS_SYNC_MINUTE = 10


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


def main():
    last_metrics_sync_date = None

    while True:
        try:
            sync_disclosures()
        except Exception as error:
            print(f"공시 수집 실패: {error}")

        now = datetime.now(KOREA_TIMEZONE)

        if should_sync_metrics(now, last_metrics_sync_date):
            try:
                print("일일 퀀트 지표 갱신 시작")
                sync_metrics()
                last_metrics_sync_date = now.date().isoformat()
                print("일일 퀀트 지표 갱신 완료")
            except Exception as error:
                print(f"일일 퀀트 지표 갱신 실패: {error}")

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()