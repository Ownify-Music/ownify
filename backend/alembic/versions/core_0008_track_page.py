"""The loudness range of a track and the tracks heard together with it.

Revision ID: core_0008
Revises: core_0007
Create Date: 2026-12-25 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0008"
down_revision: str | None = "core_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tracks", sa.Column("loudness_range_lu", sa.Float(), nullable=True))
    op.create_table(
        "similar_tracks",
        # folded artist and title
        sa.Column("track_key", sa.String(), primary_key=True),
        # the closest first; empty = nothing known
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("similar_tracks")
    with op.batch_alter_table("tracks") as batch:
        batch.drop_column("loudness_range_lu")
