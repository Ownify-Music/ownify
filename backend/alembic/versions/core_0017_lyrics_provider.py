"""Which provider the lyrics of a track came from.

Revision ID: core_0017
Revises: core_0016
Create Date: 2026-12-26 00:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0017"
down_revision: str | None = "core_0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tracks", sa.Column("lyrics_provider", sa.String()))


def downgrade() -> None:
    op.drop_column("tracks", "lyrics_provider")
