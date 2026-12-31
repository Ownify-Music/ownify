"""What the lyrics search found and what the model translated.

Revision ID: core_0009
Revises: core_0008
Create Date: 2026-12-26 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0009"
down_revision: str | None = "core_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # the language and mode of the last translation, "ru:bilingual"
    op.add_column("tracks", sa.Column("translated_as", sa.String(), nullable=True))
    op.create_table(
        "lyrics_cache",
        # folded names
        sa.Column("artist_key", sa.String(), primary_key=True),
        sa.Column("title_key", sa.String(), primary_key=True),
        sa.Column("album_key", sa.String(), primary_key=True),
        # whole seconds; tells two recordings of one name apart
        sa.Column("duration", sa.Integer(), nullable=True),
        # synced | plain | none
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("provider", sa.String(), nullable=True),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )
    op.create_table(
        "llm_cache",
        # SHA-256 of everything the answer depends on
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("llm_cache")
    op.drop_table("lyrics_cache")
    with op.batch_alter_table("tracks") as batch:
        batch.drop_column("translated_as")
