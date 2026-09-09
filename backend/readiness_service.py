from datetime import datetime

from data_status_service import get_data_status
from database import check_connection


def get_readiness_status(now: datetime | None = None) -> dict:
    """Read persisted operational state; never trigger collection work."""
    try:
        check_connection()
        data_status = get_data_status(now=now)
    except Exception as error:
        return {
            "ready": False,
            "database": {"connected": False},
            "worker": None,
            "collections": None,
            "detail": f"데이터베이스 연결 확인 실패: {error}",
        }

    worker = data_status["worker"]
    return {
        "ready": worker["is_healthy"],
        "database": {"connected": True},
        "worker": worker,
        "collections": {
            "last_successful_disclosure_at": data_status["disclosures"]["last_success_at"],
            "last_successful_metric_at": data_status["metrics"]["last_successful_finished_at"],
        },
    }
