"""Kinds of messages, quiet hours and the messages they hold.

Revision ID: core_0015
Revises: core_0014
Create Date: 2026-12-25 23:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0015"
down_revision: str | None = "core_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.add_column("user_settings", sa.Column("notify_lyrics", sa.Boolean()))
    op.add_column("user_settings", sa.Column("notify_scans", sa.Boolean()))
    op.add_column("user_settings", sa.Column("quiet_hours", sa.String(length=5)))
    op.create_table(
        "held_notifications",
        sa.Column(
            "telegram_user_id", _TELEGRAM_ID, primary_key=True, autoincrement=False
        ),
        sa.Column("request_id", sa.String(), primary_key=True),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("held_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("held_notifications")
    op.drop_column("user_settings", "quiet_hours")
    op.drop_column("user_settings", "notify_scans")
    op.drop_column("user_settings", "notify_lyrics")
