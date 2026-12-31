"""What the actions of the module containers do and have done.

Revision ID: core_0007
Revises: core_0006
Create Date: 2026-12-24 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0007"
down_revision: str | None = "core_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "extension_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("extension", sa.String(32), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("telegram_user_id", _TELEGRAM_ID, nullable=False),
        sa.Column("target_kind", sa.String(16), nullable=True),
        sa.Column("target_id", sa.String(), nullable=True),
        sa.Column("params", sa.JSON(), nullable=False),
        # running | done | failed
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=True),
        sa.Column("note", sa.String(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("error_code", sa.String(), nullable=True),
        # bot | mini_app
        sa.Column("origin", sa.String(16), nullable=False),
        # whether its end is told in the bot
        sa.Column("notify", sa.Boolean(), nullable=False),
        # without a report for this long the job has failed
        sa.Column("timeout_seconds", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
    )
    op.create_index(
        "ix_extension_jobs_owner",
        "extension_jobs",
        ["telegram_user_id", "extension", "action", "created_at"],
    )
    op.create_index("ix_extension_jobs_state", "extension_jobs", ["state"])


def downgrade() -> None:
    op.drop_index("ix_extension_jobs_state", table_name="extension_jobs")
    op.drop_index("ix_extension_jobs_owner", table_name="extension_jobs")
    op.drop_table("extension_jobs")
