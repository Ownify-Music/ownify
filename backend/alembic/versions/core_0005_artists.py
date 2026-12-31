"""What open databases know about the library's artists (a cache).

Revision ID: core_0005
Revises: core_0004
Create Date: 2026-12-24 00:00:00

``artist_names`` maps a folded name to a MusicBrainz id (NULL = nobody
certain), ``artists`` holds the profile, ``artist_biographies`` one text per
language, ``artist_releases`` the discography.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0005"
down_revision: str | None = "core_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "artists",
        sa.Column("mbid", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("disambiguation", sa.String(), nullable=True),
        sa.Column("country", sa.String(), nullable=True),
        sa.Column("genres", sa.JSON(), nullable=True),
        sa.Column("links", sa.JSON(), nullable=True),
        sa.Column("wikidata_id", sa.String(), nullable=True),
        sa.Column("similar", sa.JSON(), nullable=True),
        sa.Column("profile_at", sa.String(), nullable=True),
        sa.Column("similar_at", sa.String(), nullable=True),
        sa.Column("releases_at", sa.String(), nullable=True),
    )
    op.create_table(
        "artist_names",
        sa.Column("name_key", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("mbid", sa.String(36), nullable=True),
        sa.Column("checked_at", sa.String(), nullable=False),
    )
    op.create_table(
        "artist_biographies",
        sa.Column("mbid", sa.String(36), primary_key=True),
        sa.Column("language", sa.String(), primary_key=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("url", sa.String(), nullable=True),
        sa.Column("fetched_at", sa.String(), nullable=False),
    )
    op.create_table(
        "artist_releases",
        sa.Column("mbid", sa.String(36), primary_key=True),
        sa.Column("release_group", sa.String(36), primary_key=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("first_release_date", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("artist_releases")
    op.drop_table("artist_biographies")
    op.drop_table("artist_names")
    op.drop_table("artists")
