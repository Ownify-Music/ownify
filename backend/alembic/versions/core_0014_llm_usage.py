"""Tokens of the language model by person and day.

Revision ID: core_0014
Revises: core_0013
Create Date: 2026-12-25 23:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0014"
down_revision: str | None = "core_0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "llm_usage",
        sa.Column("day", sa.String(length=10), primary_key=True),
        sa.Column(
            "telegram_user_id", _TELEGRAM_ID, primary_key=True, autoincrement=False
        ),
        sa.Column("calls", sa.Integer(), nullable=False),
        sa.Column("tokens", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("llm_usage")
