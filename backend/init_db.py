from sqlalchemy import text

from database import engine
from models import Base

Base.metadata.create_all(bind=engine)

# `create_all` does not alter already-created tables. These additive statements
# make existing deployments compatible without deleting historical rows.
with engine.begin() as connection:
    connection.execute(
        text(
            "ALTER TABLE users "
            "ADD COLUMN IF NOT EXISTS session_version INTEGER NOT NULL DEFAULT 1"
        )
    )
    connection.execute(
        text(
            "ALTER TABLE disclosures "
            "ADD COLUMN IF NOT EXISTS receipt_no VARCHAR(20)"
        )
    )
    connection.execute(
        text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_disclosures_receipt_no "
            "ON disclosures (receipt_no) "
            "WHERE receipt_no IS NOT NULL"
        )
    )
    connection.execute(
        text(
            "ALTER TABLE ranking_snapshots "
            "ADD COLUMN IF NOT EXISTS metric_sync_run_id INTEGER"
        )
    )
    connection.execute(
        text(
            "ALTER TABLE metric_sync_runs "
            "ADD COLUMN IF NOT EXISTS data_unavailable_count INTEGER NOT NULL DEFAULT 0"
        )
    )
    connection.execute(
        text(
            "ALTER TABLE metric_sync_runs "
            "ADD COLUMN IF NOT EXISTS transient_failure_count INTEGER NOT NULL DEFAULT 0"
        )
    )
    connection.execute(
        text(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "uq_stock_metric_stock_date "
            "ON stock_metrics (stock_code, measured_at)"
        )
    )
    connection.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_ranking_snapshots_metric_sync_run_id "
            "ON ranking_snapshots (metric_sync_run_id)"
        )
    )
    connection.execute(
        text(
            "DO $$ "
            "BEGIN "
            "IF NOT EXISTS ("
            "SELECT 1 FROM pg_constraint "
            "WHERE conname = 'fk_ranking_snapshots_metric_sync_run'"
            ") THEN "
            "ALTER TABLE ranking_snapshots "
            "ADD CONSTRAINT fk_ranking_snapshots_metric_sync_run "
            "FOREIGN KEY (metric_sync_run_id) "
            "REFERENCES metric_sync_runs(id); "
            "END IF; "
            "END $$;"
        )
    )

print("데이터베이스 표 생성 완료")
