from datetime import datetime

from sqlalchemy import desc, func, select

from database import SessionLocal
from models import Disclosure, DisclosureSyncRun, DisclosureSyncState, MetricSyncRun
from worker_heartbeat_repository import get_worker_status


DISCLOSURE_SOURCE = "opendart"


def get_data_status(now: datetime | None = None) -> dict:
    """Return persisted collection freshness data without side effects."""
    db = SessionLocal()

    try:
        latest_successful_metric_run = db.scalars(
            select(MetricSyncRun)
            .where(MetricSyncRun.status == "success")
            .order_by(desc(MetricSyncRun.finished_at), desc(MetricSyncRun.id))
            .limit(1)
        ).first()
        latest_metric_run = db.scalars(
            select(MetricSyncRun)
            .order_by(desc(MetricSyncRun.finished_at), desc(MetricSyncRun.id))
            .limit(1)
        ).first()
        disclosure_state = db.get(DisclosureSyncState, DISCLOSURE_SOURCE)
        latest_disclosure_run = db.scalars(
            select(DisclosureSyncRun)
            .order_by(desc(DisclosureSyncRun.finished_at), desc(DisclosureSyncRun.id))
            .limit(1)
        ).first()
        latest_disclosure_received_at = db.scalar(
            select(func.max(Disclosure.received_at))
        )

        return {
            "metrics": {
                "last_successful_krx_market_date": (
                    latest_successful_metric_run.krx_market_date
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_finished_at": (
                    latest_successful_metric_run.finished_at
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_target_count": (
                    latest_successful_metric_run.target_count
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_count": (
                    latest_successful_metric_run.success_count
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_failure_count": (
                    latest_successful_metric_run.failure_count
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_data_unavailable_count": (
                    latest_successful_metric_run.data_unavailable_count
                    if latest_successful_metric_run is not None
                    else None
                ),
                "last_successful_transient_failure_count": (
                    latest_successful_metric_run.transient_failure_count
                    if latest_successful_metric_run is not None
                    else None
                ),
                "latest_run_status": (
                    latest_metric_run.status if latest_metric_run is not None else None
                ),
                "latest_run_target_count": (
                    latest_metric_run.target_count
                    if latest_metric_run is not None
                    else None
                ),
                "latest_run_success_count": (
                    latest_metric_run.success_count
                    if latest_metric_run is not None
                    else None
                ),
                "latest_run_failure_count": (
                    latest_metric_run.failure_count
                    if latest_metric_run is not None
                    else None
                ),
                "latest_run_data_unavailable_count": (
                    latest_metric_run.data_unavailable_count
                    if latest_metric_run is not None
                    else None
                ),
                "latest_run_transient_failure_count": (
                    latest_metric_run.transient_failure_count
                    if latest_metric_run is not None
                    else None
                ),
            },
            "disclosures": {
                "last_success_at": (
                    disclosure_state.last_success_at
                    if disclosure_state is not None
                    else None
                ),
                "latest_received_at": latest_disclosure_received_at,
                "latest_run_status": (
                    latest_disclosure_run.status
                    if latest_disclosure_run is not None
                    else None
                ),
            },
            "worker": get_worker_status(now=now),
        }
    finally:
        db.close()
