"""Per-user settings of the extensions in one JSON column.

Revision ID: core_0002
Revises: core_0001
Create Date: 2026-12-13 00:00:00

``user_settings.extension_settings`` holds the settings extensions add
(``ExtensionRegistry.add_user_settings``) as one JSON object; a key left out
means the server default. The two setting columns of the baseline that only
an extension uses move into it under their own names; the columns stay,
unused, because migrations only add.
"""

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0002"
down_revision: str | None = "core_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_MOVED = ("playlist_group_ratio", "playlist_small_album_tracks")


def upgrade() -> None:
    op.add_column(
        "user_settings", sa.Column("extension_settings", sa.JSON(), nullable=True)
    )
    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            f"SELECT telegram_user_id, {', '.join(_MOVED)} FROM user_settings "
            f"WHERE {' OR '.join(f'{name} IS NOT NULL' for name in _MOVED)}"
        )
    ).fetchall()
    for row in rows:
        values = {
            name: value
            for name, value in zip(_MOVED, row[1:], strict=True)
            if value is not None
        }
        bind.execute(
            sa.text(
                "UPDATE user_settings SET extension_settings = :values "
                "WHERE telegram_user_id = :user"
            ),
            {"values": json.dumps(values), "user": row[0]},
        )


def downgrade() -> None:
    with op.batch_alter_table("user_settings") as batch:
        batch.drop_column("extension_settings")
