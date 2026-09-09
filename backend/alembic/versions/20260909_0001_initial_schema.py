"""Create the initial K-Stock Quant schema.

This revision is deliberately a static snapshot of the application schema.
Do not replace it with ``metadata.create_all``: a baseline must remain
reproducible when models change in later releases.
"""

from alembic import op
import sqlalchemy as sa


revision = "20260909_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "disclosures",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("stock_code", sa.String(length=6)),
        sa.Column("receipt_no", sa.String(length=20)),
        sa.Column("report_name", sa.Text(), nullable=False),
        sa.Column("received_at", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_disclosures_receipt_no", "disclosures", ["receipt_no"], unique=True)

    op.create_table(
        "disclosure_sync_states",
        sa.Column("source", sa.String(length=50), primary_key=True),
        sa.Column("last_success_at", sa.DateTime(), nullable=False),
        sa.Column("last_received_at", sa.Date()),
        sa.Column("last_receipt_no", sa.String(length=20)),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "disclosure_sync_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error_summary", sa.Text()),
    )
    op.create_index("ix_disclosure_sync_runs_status", "disclosure_sync_runs", ["status"])
    op.create_table(
        "worker_heartbeats",
        sa.Column("worker_name", sa.String(length=100), primary_key=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("last_heartbeat_at", sa.DateTime(), nullable=False),
        sa.Column("last_error", sa.Text()),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_worker_heartbeats_last_heartbeat_at", "worker_heartbeats", ["last_heartbeat_at"])

    op.create_table(
        "stocks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("corp_code", sa.String(length=8), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("market", sa.String(length=20)),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_stocks_stock_code", "stocks", ["stock_code"], unique=True)
    op.create_index("ix_stocks_corp_code", "stocks", ["corp_code"], unique=True)
    op.create_table(
        "stock_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("measured_at", sa.Date(), nullable=False),
        sa.Column("roe", sa.Float()),
        sa.Column("eps", sa.Float()),
        sa.Column("per", sa.Float()),
        sa.Column("pbr", sa.Float()),
        sa.Column("momentum_score", sa.Float()),
        sa.Column("total_score", sa.Float()),
        sa.UniqueConstraint("stock_code", "measured_at", name="uq_stock_metric_stock_date"),
    )
    op.create_index("ix_stock_metrics_stock_code", "stock_metrics", ["stock_code"])
    op.create_table(
        "metric_sync_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=False),
        sa.Column("krx_market_date", sa.Date()),
        sa.Column("target_count", sa.Integer(), nullable=False),
        sa.Column("success_count", sa.Integer(), nullable=False),
        sa.Column("failure_count", sa.Integer(), nullable=False),
        sa.Column("data_unavailable_count", sa.Integer(), nullable=False),
        sa.Column("transient_failure_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error_summary", sa.Text()),
    )
    op.create_index("ix_metric_sync_runs_krx_market_date", "metric_sync_runs", ["krx_market_date"])
    op.create_index("ix_metric_sync_runs_status", "metric_sync_runs", ["status"])
    op.create_table(
        "ranking_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("metric_sync_run_id", sa.Integer()),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("quality_score", sa.Float()),
        sa.Column("value_score", sa.Float()),
        sa.Column("momentum_score", sa.Float()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["metric_sync_run_id"], ["metric_sync_runs.id"], name="fk_ranking_snapshots_metric_sync_run"
        ),
        sa.UniqueConstraint("snapshot_date", "stock_code", name="uq_ranking_snapshot_date_stock"),
    )
    op.create_index("ix_ranking_snapshots_metric_sync_run_id", "ranking_snapshots", ["metric_sync_run_id"])
    op.create_index("ix_ranking_snapshots_snapshot_date", "ranking_snapshots", ["snapshot_date"])
    op.create_index("ix_ranking_snapshots_stock_code", "ranking_snapshots", ["stock_code"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("session_version", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table(
        "login_failures",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("client_ip", sa.String(length=45), nullable=False),
        sa.Column("failure_count", sa.Integer(), nullable=False),
        sa.Column("first_failed_at", sa.DateTime()),
        sa.Column("last_failed_at", sa.DateTime()),
        sa.Column("locked_until", sa.DateTime()),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("email", "client_ip", name="uq_login_failure_email_ip"),
    )
    op.create_index("ix_login_failures_email", "login_failures", ["email"])
    op.create_table(
        "user_favorites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "stock_code", name="uq_user_favorite_stock"),
    )
    op.create_index("ix_user_favorites_user_id", "user_favorites", ["user_id"])
    op.create_index("ix_user_favorites_stock_code", "user_favorites", ["stock_code"])
    op.create_table(
        "user_ranking_strategies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("quality_weight", sa.Float(), nullable=False),
        sa.Column("value_weight", sa.Float(), nullable=False),
        sa.Column("momentum_weight", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_ranking_strategy_user"),
    )
    op.create_index("ix_user_ranking_strategies_user_id", "user_ranking_strategies", ["user_id"])
    op.create_table(
        "user_notification_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("rank_change_threshold", sa.Integer(), nullable=False),
        sa.Column("score_change_threshold", sa.Integer(), nullable=False),
        sa.Column("notify_rank_up", sa.Boolean(), nullable=False),
        sa.Column("notify_rank_down", sa.Boolean(), nullable=False),
        sa.Column("notify_score_up", sa.Boolean(), nullable=False),
        sa.Column("notify_score_down", sa.Boolean(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_notification_settings_user"),
    )
    op.create_index("ix_user_notification_settings_user_id", "user_notification_settings", ["user_id"])
    op.create_table(
        "user_notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=False),
        sa.Column("ranking_snapshot_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("notification_type", sa.String(length=30), nullable=False),
        sa.Column("previous_rank", sa.Integer()),
        sa.Column("current_rank", sa.Integer()),
        sa.Column("previous_total_score", sa.Float()),
        sa.Column("current_total_score", sa.Float()),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("read_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ranking_snapshot_id"], ["ranking_snapshots.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "user_id", "stock_code", "ranking_snapshot_id", "notification_type",
            name="uq_user_notification_snapshot_type",
        ),
    )
    op.create_index("ix_user_notifications_user_id", "user_notifications", ["user_id"])
    op.create_index("ix_user_notifications_stock_code", "user_notifications", ["stock_code"])
    op.create_index("ix_user_notifications_ranking_snapshot_id", "user_notifications", ["ranking_snapshot_id"])
    op.create_index("ix_user_notifications_snapshot_date", "user_notifications", ["snapshot_date"])
    op.create_index("ix_user_notifications_is_read", "user_notifications", ["is_read"])


def downgrade() -> None:
    raise NotImplementedError("The baseline migration intentionally has no destructive downgrade.")
