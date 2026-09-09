from datetime import date, datetime

import main as api_main
from data_status_service import get_data_status
from database import SessionLocal
from models import Disclosure, DisclosureSyncRun, DisclosureSyncState, MetricSyncRun


def test_data_status_returns_empty_state_without_collection_history():
    assert api_main.data_status() == {
        "metrics": {
            "last_successful_krx_market_date": None,
            "last_successful_finished_at": None,
            "last_successful_target_count": None,
            "last_successful_count": None,
            "last_successful_failure_count": None,
            "last_successful_data_unavailable_count": None,
            "last_successful_transient_failure_count": None,
            "latest_run_status": None,
            "latest_run_target_count": None,
            "latest_run_success_count": None,
            "latest_run_failure_count": None,
            "latest_run_data_unavailable_count": None,
            "latest_run_transient_failure_count": None,
        },
        "disclosures": {
            "last_success_at": None,
            "latest_received_at": None,
            "latest_run_status": None,
        },
        "worker": {
            "is_healthy": False,
            "last_heartbeat_at": None,
            "started_at": None,
            "last_error": None,
            "stale_after_seconds": 1800,
        },
    }


def test_data_status_uses_last_successful_metrics_and_latest_run_status():
    db = SessionLocal()
    try:
        db.add_all(
            [
                MetricSyncRun(
                    started_at=datetime(2026, 1, 2, 18, 0),
                    finished_at=datetime(2026, 1, 2, 18, 1),
                    krx_market_date=date(2026, 1, 2),
                    target_count=20,
                    success_count=20,
                    failure_count=0,
                    status="success",
                    error_summary=None,
                ),
                MetricSyncRun(
                    started_at=datetime(2026, 1, 3, 18, 0),
                    finished_at=datetime(2026, 1, 3, 18, 1),
                    krx_market_date=date(2026, 1, 3),
                    target_count=20,
                    success_count=4,
                    failure_count=16,
                    status="failed",
                    error_summary="mock failure",
                ),
                DisclosureSyncState(
                    source="opendart",
                    last_success_at=datetime(2026, 1, 3, 19, 0),
                    last_received_at=date(2026, 1, 2),
                    last_receipt_no="202601020001",
                ),
                DisclosureSyncRun(
                    started_at=datetime(2026, 1, 3, 19, 0),
                    finished_at=datetime(2026, 1, 3, 19, 1),
                    status="failed",
                    error_summary="mock OpenDART failure",
                ),
                Disclosure(
                    company="테스트회사",
                    stock_code="005930",
                    receipt_no="202601040001",
                    report_name="테스트 공시",
                    received_at=date(2026, 1, 4),
                ),
            ]
        )
        db.commit()
    finally:
        db.close()

    status = get_data_status()

    assert status["metrics"] == {
        "last_successful_krx_market_date": date(2026, 1, 2),
        "last_successful_finished_at": datetime(2026, 1, 2, 18, 1),
        "last_successful_target_count": 20,
        "last_successful_count": 20,
        "last_successful_failure_count": 0,
        "last_successful_data_unavailable_count": 0,
        "last_successful_transient_failure_count": 0,
        "latest_run_status": "failed",
        "latest_run_target_count": 20,
        "latest_run_success_count": 4,
        "latest_run_failure_count": 16,
        "latest_run_data_unavailable_count": 0,
        "latest_run_transient_failure_count": 0,
    }
    assert status["disclosures"] == {
        "last_success_at": datetime(2026, 1, 3, 19, 0),
        "latest_received_at": date(2026, 1, 4),
        "latest_run_status": "failed",
    }
    assert status["worker"]["is_healthy"] is False
