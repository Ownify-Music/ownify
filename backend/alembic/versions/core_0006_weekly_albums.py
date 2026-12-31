"""The album of the week, and who wants to hear about it.

Revision ID: core_0006
Revises: core_0005
Create Date: 2026-12-24 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0006"
down_revision: str | None = "core_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "weekly_albums",
        # the ISO week, "2026-W53"
        sa.Column("week", sa.String(8), primary_key=True),
        sa.Column("artist", sa.String(), nullable=False),
        sa.Column("album", sa.String(), nullable=False),
        sa.Column("album_id", sa.String(), nullable=False),
        sa.Column("chosen_at", sa.String(), nullable=False),
        sa.Column("announced_at", sa.String(), nullable=True),
    )
    op.add_column("user_settings", sa.Column("weekly_album", sa.Boolean()))


def downgrade() -> None:
    op.drop_column("user_settings", "weekly_album")
    op.drop_table("weekly_albums")
