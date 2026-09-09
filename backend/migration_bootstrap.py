"""Safely adopt an existing K-Stock Quant database into Alembic.

An unversioned empty database receives the initial revision normally. An
unversioned database that already has application tables is *only* stamped
after a read-only baseline compatibility check. This prevents an initial
``CREATE TABLE`` migration from colliding with an existing deployment.
"""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from database_url import get_database_url


BASELINE_REVISION = "20260909_0001"

# This is intentionally a static snapshot of the initial revision, rather
# than Base.metadata. Future model changes must be delivered by a revision and
# must not alter how an unversioned legacy database is classified.
BASELINE_REQUIRED_COLUMNS: dict[str, set[str]] = {
    "disclosures": {"id", "company", "stock_code", "receipt_no", "report_name", "received_at", "created_at"},
    "disclosure_sync_states": {"source", "last_success_at", "last_received_at", "last_receipt_no", "updated_at"},
    "disclosure_sync_runs": {"id", "started_at", "finished_at", "status", "error_summary"},
    "worker_heartbeats": {"worker_name", "started_at", "last_heartbeat_at", "last_error", "updated_at"},
    "stocks": {"id", "stock_code", "corp_code", "company", "market", "updated_at"},
    "stock_metrics": {"id", "stock_code", "measured_at", "roe", "eps", "per", "pbr", "momentum_score", "total_score"},
    "metric_sync_runs": {"id", "started_at", "finished_at", "krx_market_date", "target_count", "success_count", "failure_count", "data_unavailable_count", "transient_failure_count", "status", "error_summary"},
    "ranking_snapshots": {"id", "metric_sync_run_id", "snapshot_date", "stock_code", "rank", "total_score", "quality_score", "value_score", "momentum_score", "created_at"},
    "users": {"id", "email", "password_hash", "session_version", "is_active", "created_at"},
    "login_failures": {"id", "email", "client_ip", "failure_count", "first_failed_at", "last_failed_at", "locked_until", "updated_at"},
    "user_favorites": {"id", "user_id", "stock_code", "created_at"},
    "user_ranking_strategies": {"id", "user_id", "quality_weight", "value_weight", "momentum_weight", "updated_at"},
    "user_notification_settings": {"id", "user_id", "rank_change_threshold", "score_change_threshold", "notify_rank_up", "notify_rank_down", "notify_score_up", "notify_score_down", "updated_at"},
    "user_notifications": {"id", "user_id", "stock_code", "company", "ranking_snapshot_id", "snapshot_date", "notification_type", "previous_rank", "current_rank", "previous_total_score", "current_total_score", "is_read", "read_at", "created_at"},
}


class LegacySchemaMismatchError(RuntimeError):
    """Raised before any Alembic state is written for an incompatible DB."""


def migration_config(database_url: str | None = None) -> Config:
    config = Config(str(Path(__file__).with_name("alembic.ini")))
    if database_url is None:
        database_url = get_database_url()
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def existing_alembic_revision(connection, table_names: set[str]) -> str | None:
    if "alembic_version" not in table_names:
        return None
    versions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    if len(versions) > 1:
        raise LegacySchemaMismatchError("alembic_version에 여러 revision이 있어 자동 전환을 중단합니다.")
    return versions[0] if versions else None


def baseline_compatibility_errors(engine) -> tuple[bool, list[str]]:
    """Inspect only schema metadata; no application table is written here."""
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    existing_application_tables = table_names & set(BASELINE_REQUIRED_COLUMNS)
    if not existing_application_tables:
        return False, []

    errors: list[str] = []
    for table_name, required_columns in BASELINE_REQUIRED_COLUMNS.items():
        if table_name not in table_names:
            errors.append(f"필수 표 누락: {table_name}")
            continue
        actual_columns = {column["name"] for column in inspector.get_columns(table_name)}
        missing_columns = sorted(required_columns - actual_columns)
        if missing_columns:
            errors.append(f"필수 컬럼 누락: {table_name} ({', '.join(missing_columns)})")
    return True, errors


def upgrade_with_safe_baseline(config: Config) -> str:
    """Run normal upgrade, or safely stamp a verified legacy baseline once."""
    database_url = config.get_main_option("sqlalchemy.url")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            table_names = set(inspect(connection).get_table_names())
            revision = existing_alembic_revision(connection, table_names)

        if revision is not None:
            command.upgrade(config, "head")
            return "upgraded"

        has_existing_schema, errors = baseline_compatibility_errors(engine)
        if not has_existing_schema:
            command.upgrade(config, "head")
            return "initialized"
        if errors:
            details = "; ".join(errors)
            raise LegacySchemaMismatchError(
                "기존 K-Stock Quant DB가 initial baseline과 호환되지 않아 자동 stamp를 중단합니다: "
                f"{details}"
            )

        command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")
        return "stamped_and_upgraded"
    finally:
        engine.dispose()


def main() -> None:
    result = upgrade_with_safe_baseline(migration_config())
    messages = {
        "initialized": "빈 DB에 Alembic initial migration을 적용했습니다.",
        "stamped_and_upgraded": "호환되는 기존 DB에 baseline을 기록하고 Alembic upgrade를 완료했습니다.",
        "upgraded": "기존 Alembic revision에서 upgrade를 완료했습니다.",
    }
    print(messages[result])


if __name__ == "__main__":
    main()
