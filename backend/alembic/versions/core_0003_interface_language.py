"""Interface language of a user, and the lyrics languages they used last.

Revision ID: core_0003
Revises: core_0002
Create Date: 2026-12-23 00:00:00

``interface_language`` is a setting (NULL = follow Telegram).
``telegram_language`` (the language code a client reported last, as received)
and ``recent_languages`` (lyrics languages, newest first) are recorded facts.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0003"
down_revision: str | None = "core_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMNS = (
    ("interface_language", sa.String()),
    ("telegram_language", sa.String()),
    ("recent_languages", sa.JSON()),
)


def upgrade() -> None:
    for name, kind in _COLUMNS:
        op.add_column("user_settings", sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("user_settings") as batch:
        for name, _kind in reversed(_COLUMNS):
            batch.drop_column(name)
