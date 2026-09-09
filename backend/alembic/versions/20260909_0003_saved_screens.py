"""Add user-owned saved screener conditions."""

from alembic import op
import sqlalchemy as sa


revision = "20260909_0003"
down_revision = "20260909_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "saved_screens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("filters", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "name", name="uq_saved_screens_user_name"),
    )
    op.create_index("ix_saved_screens_user_id", "saved_screens", ["user_id"])


def downgrade() -> None:
    raise NotImplementedError("Saved screens migration has no destructive downgrade.")
