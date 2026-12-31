"""Why a request failed, as a problem code.

Revision ID: core_0004
Revises: core_0003
Create Date: 2026-12-23 00:00:00

``error_code`` with ``error_params`` stands next to the English ``error``;
rows of before have neither and keep showing their ``error``.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0004"
down_revision: str | None = "core_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("requests", sa.Column("error_code", sa.String(), nullable=True))
    op.add_column("requests", sa.Column("error_params", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("requests") as batch:
        batch.drop_column("error_params")
        batch.drop_column("error_code")
