"""The devices people are signed in on, and the codes for new ones.

Revision ID: core_0020
Revises: core_0019
Create Date: 2026-12-31 19:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0020"
down_revision: str | None = "core_0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "devices",
        sa.Column("id", sa.String(length=32), primary_key=True),
        sa.Column("telegram_user_id", _TELEGRAM_ID, nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("last_seen_at", sa.String(), nullable=False),
        sa.Column("last_address", sa.String(length=64), nullable=True),
        sa.UniqueConstraint("token_hash", name="uq_devices_token_hash"),
    )
    op.create_index("ix_devices_telegram_user_id", "devices", ["telegram_user_id"])
    op.create_table(
        "device_codes",
        sa.Column("code_hash", sa.String(length=64), primary_key=True),
        sa.Column("telegram_user_id", _TELEGRAM_ID, nullable=False),
        sa.Column("expires_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("device_codes")
    op.drop_index("ix_devices_telegram_user_id", table_name="devices")
    op.drop_table("devices")
