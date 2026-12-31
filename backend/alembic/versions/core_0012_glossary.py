"""How words of an artist's songs are translated.

Revision ID: core_0012
Revises: core_0011
Create Date: 2026-12-25 18:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0012"
down_revision: str | None = "core_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "glossary_terms",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("artist_key", sa.String(), nullable=False),
        sa.Column("artist_name", sa.String(), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=False),
        sa.Column("original_key", sa.String(), nullable=False),
        sa.Column("original", sa.String(), nullable=False),
        sa.Column("translation", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=True),
        sa.Column("telegram_user_id", _TELEGRAM_ID, nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.UniqueConstraint(
            "artist_key", "language", "original_key", name="uq_glossary_terms_original"
        ),
    )


def downgrade() -> None:
    op.drop_table("glossary_terms")
