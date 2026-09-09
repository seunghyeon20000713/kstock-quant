from datetime import datetime, timedelta

from database import SessionLocal
from models import WorkerHeartbeat


WORKER_NAME = "default"
WORKER_HEARTBEAT_STALE_AFTER_SECONDS = 1_800


def record_worker_heartbeat(
    *,
    worker_name: str = WORKER_NAME,
    now: datetime | None = None,
    started: bool = False,
    error_summary: str | None = None,
    clear_error: bool = False,
) -> None:
    timestamp = now or datetime.now()
    db = SessionLocal()
    try:
        with db.begin():
            heartbeat = db.get(WorkerHeartbeat, worker_name)
            if heartbeat is None:
                db.add(
                    WorkerHeartbeat(
                        worker_name=worker_name,
                        started_at=timestamp,
                        last_heartbeat_at=timestamp,
                        last_error=error_summary,
                    )
                )
                return

            heartbeat.last_heartbeat_at = timestamp
            if started:
                heartbeat.started_at = timestamp
            if error_summary is not None:
                heartbeat.last_error = error_summary[:2_000]
            elif clear_error:
                heartbeat.last_error = None
    finally:
        db.close()


def get_worker_status(now: datetime | None = None) -> dict:
    reference_time = now or datetime.now()
    db = SessionLocal()
    try:
        heartbeat = db.get(WorkerHeartbeat, WORKER_NAME)
        last_heartbeat_at = heartbeat.last_heartbeat_at if heartbeat else None
        is_healthy = bool(
            last_heartbeat_at
            and reference_time - last_heartbeat_at
            <= timedelta(seconds=WORKER_HEARTBEAT_STALE_AFTER_SECONDS)
        )
        return {
            "is_healthy": is_healthy,
            "last_heartbeat_at": last_heartbeat_at,
            "started_at": heartbeat.started_at if heartbeat else None,
            "last_error": heartbeat.last_error if heartbeat else None,
            "stale_after_seconds": WORKER_HEARTBEAT_STALE_AFTER_SECONDS,
        }
    finally:
        db.close()
