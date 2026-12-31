"""Every call to the language model with its cost.

Revision ID: core_0016
Revises: core_0015
Create Date: 2026-12-25 23:45:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0016"
down_revision: str | None = "core_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "llm_calls",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("day", sa.String(length=10), nullable=False),
        sa.Column("telegram_user_id", _TELEGRAM_ID),
        sa.Column("request_id", sa.String()),
        sa.Column("track_id", sa.Integer()),
        sa.Column("extension", sa.String()),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Float()),
    )
    op.create_index("ix_llm_calls_day", "llm_calls", ["day"])


def downgrade() -> None:
    op.drop_index("ix_llm_calls_day", table_name="llm_calls")
    op.drop_table("llm_calls")
