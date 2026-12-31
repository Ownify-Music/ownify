"""Requests whose files were deleted, and small values the server keeps.

Revision ID: core_0010
Revises: core_0009
Create Date: 2026-12-25 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0010"
down_revision: str | None = "core_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # when the last file of the request was deleted from the library
    op.add_column("requests", sa.Column("deleted_at", sa.String(), nullable=True))
    op.create_table(
        "server_state",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", sa.JSON(), nullable=True),
        sa.Column("updated_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("server_state")
    with op.batch_alter_table("requests") as batch:
        batch.drop_column("deleted_at")
