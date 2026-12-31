"""What was cut off a track, and what became of its long silence.

Revision ID: core_0019
Revises: core_0018
Create Date: 2026-12-26 16:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0019"
down_revision: str | None = "core_0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tracks",
        sa.Column("trim_start_ms", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "tracks",
        sa.Column("trimmed_ms", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("tracks", sa.Column("silence_state", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("tracks", "silence_state")
    op.drop_column("tracks", "trimmed_ms")
    op.drop_column("tracks", "trim_start_ms")
