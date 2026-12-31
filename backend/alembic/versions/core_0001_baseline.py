"""The core schema: requests, tracks, processed events, user settings.

Revision ID: core_0001
Revises:
Create Date: 2026-12-04 00:00:00

The baseline of the core's own branch (``core``). An extension keeps its
tables on a branch of its own, in its own version location. A database
created before the editions were split is moved over before the migrations
run (``app.db.migrations``): its tables already hold this schema.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "core_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = ("core",)
depends_on: str | Sequence[str] | None = None

# 64 bits; in SQLite every integer has them
_TELEGRAM_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "requests",
        sa.Column("id", sa.String(length=32), primary_key=True),
        sa.Column("telegram_user_id", _TELEGRAM_ID, nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_url", sa.String(), nullable=True),
        sa.Column("text_query", sa.String(), nullable=True),
        sa.Column("artist_name", sa.String(), nullable=True),
        sa.Column("album_name", sa.String(), nullable=True),
        sa.Column(
            "request_type",
            sa.String(length=32),
            server_default=sa.text("'album'"),
            nullable=False,
        ),
        sa.Column("track_title", sa.String(), nullable=True),
        sa.Column("expected_tracks", sa.Integer(), nullable=True),
        sa.Column("telegram_chat_id", _TELEGRAM_ID, nullable=True),
        sa.Column("telegram_message_id", sa.Integer(), nullable=True),
        sa.Column("parent_request_id", sa.String(), nullable=True),
        sa.Column("gapless_verified", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("wanted_tracks", sa.JSON(), nullable=True),
        sa.Column("audio_quality", sa.String(), nullable=True),
        sa.Column("lossy", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("error", sa.String(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
    )
    op.create_index("ix_requests_parent_request_id", "requests", ["parent_request_id"])
    op.create_index(
        "ix_requests_telegram_user_id_created_at",
        "requests",
        ["telegram_user_id", "created_at"],
    )
    op.create_index("ix_requests_status", "requests", ["status"])

    op.create_table(
        "tracks",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "request_id",
            sa.String(length=32),
            sa.ForeignKey("requests.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("artist_name", sa.String(), nullable=True),
        sa.Column("album_name", sa.String(), nullable=True),
        sa.Column("track_number", sa.Integer(), nullable=True),
        sa.Column("disc_number", sa.Integer(), nullable=True),
        sa.Column("wanted", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("file_path", sa.String(), nullable=True),
        sa.Column("lyrics_status", sa.String(), nullable=False),
        sa.Column("source_language", sa.String(), nullable=True),
        sa.Column("lyrics_kind", sa.String(), nullable=True),
        sa.Column("lyrics_file_path", sa.String(), nullable=True),
        sa.Column("duration", sa.Integer(), nullable=True),
        sa.Column("isrc", sa.String(), nullable=True),
        sa.Column("codec", sa.String(), nullable=True),
        sa.Column("bit_depth", sa.Integer(), nullable=True),
        sa.Column("sample_rate", sa.Integer(), nullable=True),
        sa.Column("bitrate_kbps", sa.Integer(), nullable=True),
        sa.Column("lossy", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("lyrics_source", sa.String(), nullable=True),
        sa.Column("rg_track_gain", sa.Float(), nullable=True),
        sa.Column("rg_album_gain", sa.Float(), nullable=True),
        sa.Column("rg_track_peak", sa.Float(), nullable=True),
        sa.Column("rg_album_peak", sa.Float(), nullable=True),
        sa.Column("loudness_lufs", sa.Float(), nullable=True),
        sa.Column("enc_delay", sa.Integer(), nullable=True),
        sa.Column("enc_padding", sa.Integer(), nullable=True),
        sa.Column("leading_silence_ms", sa.Integer(), nullable=True),
        sa.Column("trailing_silence_ms", sa.Integer(), nullable=True),
        sa.Column("audio_analyzed_at", sa.String(), nullable=True),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
    )
    op.create_index(
        "ix_tracks_request_id_track_number", "tracks", ["request_id", "track_number"]
    )
    op.create_index("ix_tracks_file_path", "tracks", ["file_path"])

    op.create_table(
        "processed_events",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("received_at", sa.String(), nullable=False),
    )
    op.create_index(
        "ix_processed_events_received_at", "processed_events", ["received_at"]
    )

    op.create_table(
        "user_settings",
        sa.Column(
            "telegram_user_id", _TELEGRAM_ID, primary_key=True, autoincrement=False
        ),
        sa.Column("translation", sa.String(), nullable=True),
        sa.Column("target_language", sa.String(), nullable=True),
        sa.Column("lyrics_mode", sa.String(), nullable=True),
        sa.Column("cjk_romanize", sa.Boolean(), nullable=True),
        sa.Column("playlist_group_ratio", sa.Float(), nullable=True),
        sa.Column("playlist_small_album_tracks", sa.Integer(), nullable=True),
        sa.Column("theme", sa.String(), nullable=True),
        sa.Column("updated_at", sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("user_settings")
    op.drop_index("ix_processed_events_received_at", table_name="processed_events")
    op.drop_table("processed_events")
    op.drop_index("ix_tracks_file_path", table_name="tracks")
    op.drop_index("ix_tracks_request_id_track_number", table_name="tracks")
    op.drop_table("tracks")
    op.drop_index("ix_requests_status", table_name="requests")
    op.drop_index("ix_requests_telegram_user_id_created_at", table_name="requests")
    op.drop_index("ix_requests_parent_request_id", table_name="requests")
    op.drop_table("requests")
