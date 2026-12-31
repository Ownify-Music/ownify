"""SQLAlchemy ORM models mirroring the backend database schema."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import TELEGRAM_ID, Base


def _utc_now() -> str:
    """Return the current time as an ISO 8601 UTC string."""
    return datetime.now(UTC).isoformat()


class Request(Base):
    """A single music request submitted by a Telegram user."""

    __tablename__ = "requests"
    __table_args__ = (
        Index("ix_requests_parent_request_id", "parent_request_id"),
        # history / latest request per user, newest first
        Index(
            "ix_requests_telegram_user_id_created_at", "telegram_user_id", "created_at"
        ),
        # recovery and status scans
        Index("ix_requests_status", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=lambda: uuid.uuid4().hex,
    )
    telegram_user_id: Mapped[int] = mapped_column(TELEGRAM_ID, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String, default=None)
    text_query: Mapped[str | None] = mapped_column(String, default=None)
    artist_name: Mapped[str | None] = mapped_column(String, default=None)
    album_name: Mapped[str | None] = mapped_column(String, default=None)
    # album | track | playlist — what the request covers
    request_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="album",
        server_default=text("'album'"),
    )
    # specific track title for track requests
    track_title: Mapped[str | None] = mapped_column(String, default=None)
    # Track count of the requested album, when known (albums only)
    expected_tracks: Mapped[int | None] = mapped_column(default=None)
    # Living Status Card coordinates; absent for requests without a card
    telegram_chat_id: Mapped[int | None] = mapped_column(TELEGRAM_ID, default=None)
    telegram_message_id: Mapped[int | None] = mapped_column(default=None)
    # Playlist parent identifier; intentionally not a foreign key
    parent_request_id: Mapped[str | None] = mapped_column(String, default=None)
    # NULL = not analyzed; 1 = continuous album; 0 = not continuous
    gapless_verified: Mapped[int | None] = mapped_column(default=None)
    status: Mapped[str] = mapped_column(String, default="queued")
    # tracks the user asked for: [{"disc_number", "track_number", "title"}];
    # NULL = every track of the request is wanted
    wanted_tracks: Mapped[list[dict] | None] = mapped_column(JSON, default=None)
    # quality label of the imported files, their lowest format ("FLAC 16/44.1")
    audio_quality: Mapped[str | None] = mapped_column(String, default=None)
    # true when the imported files are lossy
    lossy: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    # why it failed: English for logs, and the problem code with its params
    # that the clients show in the user's language (NULL in older rows)
    error: Mapped[str | None] = mapped_column(String, default=None)
    error_code: Mapped[str | None] = mapped_column(String, default=None)
    error_params: Mapped[dict | None] = mapped_column(
        JSON(none_as_null=True), default=None
    )
    # when the last of its files was deleted from the library
    deleted_at: Mapped[str | None] = mapped_column(String, default=None)
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)

    tracks: Mapped[list[Track]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
    )


class Track(Base):
    """A single track belonging to a request."""

    __tablename__ = "tracks"
    __table_args__ = (
        # every per-request track lookup (SQLite does not index foreign keys)
        Index("ix_tracks_request_id_track_number", "request_id", "track_number"),
        # "is this file still used by a track" checks
        Index("ix_tracks_file_path", "file_path"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("requests.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String)
    artist_name: Mapped[str | None] = mapped_column(String, default=None)
    album_name: Mapped[str | None] = mapped_column(String, default=None)
    track_number: Mapped[int | None] = mapped_column(default=None)
    # 1-based medium of a multi-disc release; NULL when unknown
    disc_number: Mapped[int | None] = mapped_column(default=None)
    # part of the request's wanted set; unwanted tracks are not translated
    wanted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    file_path: Mapped[str | None] = mapped_column(String, default=None)
    # pending | not_found | translated | translated_low_quality |
    # untranslated | instrumental | failed
    lyrics_status: Mapped[str] = mapped_column(String, default="pending")
    # ISO 639-1 code of the fetched lyrics; NULL when detection is
    # disabled or failed
    source_language: Mapped[str | None] = mapped_column(String, default=None)
    # synced (.ttml) | plain (.txt) | None (no lyrics file written)
    lyrics_kind: Mapped[str | None] = mapped_column(String, default=None)
    lyrics_file_path: Mapped[str | None] = mapped_column(String, default=None)
    # when a user corrected a line of that file by hand
    lyrics_edited_at: Mapped[str | None] = mapped_column(String, default=None)
    # track length in whole seconds
    duration: Mapped[int | None] = mapped_column(default=None)
    isrc: Mapped[str | None] = mapped_column(String, default=None)
    # format of the file as read from it (flac, alac, aac, opus, mp3…)
    codec: Mapped[str | None] = mapped_column(String, default=None)
    bit_depth: Mapped[int | None] = mapped_column(default=None)
    sample_rate: Mapped[int | None] = mapped_column(default=None)
    bitrate_kbps: Mapped[int | None] = mapped_column(default=None)
    lossy: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    # the lyrics source that answered (``syncedlyrics`` or an extension's);
    # NULL = none yet
    lyrics_source: Mapped[str | None] = mapped_column(String, default=None)
    # who had them: a site of the search or the source itself
    lyrics_provider: Mapped[str | None] = mapped_column(String, default=None)
    # language and mode of the last translation ("ru:bilingual"); survives a
    # reset, so a run knows that it is asked for the same once more
    translated_as: Mapped[str | None] = mapped_column(String, default=None)
    # ReplayGain 2.0 gains in dB (vs the configured reference loudness)
    rg_track_gain: Mapped[float | None] = mapped_column(Float, default=None)
    rg_album_gain: Mapped[float | None] = mapped_column(Float, default=None)
    # true peaks as linear values (0..1+)
    rg_track_peak: Mapped[float | None] = mapped_column(Float, default=None)
    rg_album_peak: Mapped[float | None] = mapped_column(Float, default=None)
    # measured integrated loudness (informational)
    loudness_lufs: Mapped[float | None] = mapped_column(Float, default=None)
    # measured loudness range (LRA, EBU R128)
    loudness_range_lu: Mapped[float | None] = mapped_column(Float, default=None)
    # MP3 LAME encoder delay/padding in samples (NULL for FLAC / missing tag)
    enc_delay: Mapped[int | None] = mapped_column(default=None)
    enc_padding: Mapped[int | None] = mapped_column(default=None)
    # measured head/tail silence in milliseconds
    leading_silence_ms: Mapped[int | None] = mapped_column(default=None)
    trailing_silence_ms: Mapped[int | None] = mapped_column(default=None)
    # what was cut off the beginning, and off the whole track, in all: lyrics
    # fetched later are looked for by the old length and move by the beginning
    trim_start_ms: Mapped[int] = mapped_column(
        nullable=False, default=0, server_default="0"
    )
    trimmed_ms: Mapped[int] = mapped_column(
        nullable=False, default=0, server_default="0"
    )
    # measured | offered | kept; NULL = the two values above are of the edges only
    silence_state: Mapped[str | None] = mapped_column(String(16), default=None)
    # ISO 8601 UTC — the audio-pipeline idempotency marker
    audio_analyzed_at: Mapped[str | None] = mapped_column(String, default=None)
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)

    request: Mapped[Request] = relationship(back_populates="tracks")


class ProcessedEvent(Base):
    """A webhook event previously handled (deduplication)."""

    __tablename__ = "processed_events"
    # pruning of old webhook fingerprints
    __table_args__ = (Index("ix_processed_events_received_at", "received_at"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_type: Mapped[str] = mapped_column(String)
    received_at: Mapped[str] = mapped_column(String, default=_utc_now)


class UserSettings(Base):
    """One user's own settings; NULL = the server default from ``.env``."""

    __tablename__ = "user_settings"

    telegram_user_id: Mapped[int] = mapped_column(
        TELEGRAM_ID, primary_key=True, autoincrement=False
    )
    # auto | manual
    translation: Mapped[str | None] = mapped_column(String, default=None)
    # ISO 639-1 target language
    target_language: Mapped[str | None] = mapped_column(String, default=None)
    # translated | bilingual
    lyrics_mode: Mapped[str | None] = mapped_column(String, default=None)
    cjk_romanize: Mapped[bool | None] = mapped_column(Boolean, default=None)
    # unused since core_0002 (the values moved to extension_settings); kept
    # because migrations only add
    playlist_group_ratio: Mapped[float | None] = mapped_column(Float, default=None)
    playlist_small_album_tracks: Mapped[int | None] = mapped_column(default=None)
    # system | light | dark; "telegram" in older rows means system
    theme: Mapped[str | None] = mapped_column(String, default=None)
    # a locale of the interface; NULL = follow Telegram
    interface_language: Mapped[str | None] = mapped_column(String, default=None)
    # recorded, not settings: the language code a client reported last, and
    # the lyrics languages the user asked for, newest first
    telegram_language: Mapped[str | None] = mapped_column(String, default=None)
    recent_languages: Mapped[list[str] | None] = mapped_column(JSON, default=None)
    # whether the album of the week is sent
    weekly_album: Mapped[bool | None] = mapped_column(Boolean, default=None)
    # kinds of messages, and "23-08" or "off"
    notify_lyrics: Mapped[bool | None] = mapped_column(Boolean, default=None)
    notify_scans: Mapped[bool | None] = mapped_column(Boolean, default=None)
    quiet_hours: Mapped[str | None] = mapped_column(String(5), default=None)
    # the extensions' settings: a JSON object, a key left out = the default
    extension_settings: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, default=None
    )
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)


class WeeklyAlbum(Base):
    """The album of one week, the same for every user."""

    __tablename__ = "weekly_albums"

    # the ISO week, "2026-W53"
    week: Mapped[str] = mapped_column(String(8), primary_key=True)
    artist: Mapped[str] = mapped_column(String)
    album: Mapped[str] = mapped_column(String)
    # its id in the catalog, which changes with the tags of its files
    album_id: Mapped[str] = mapped_column(String)
    chosen_at: Mapped[str] = mapped_column(String, default=_utc_now)
    # NULL until the users were told
    announced_at: Mapped[str | None] = mapped_column(String, default=None)


class ExtensionJob(Base):
    """One action of a module's container, from the tap to its result."""

    __tablename__ = "extension_jobs"
    __table_args__ = (
        Index(
            "ix_extension_jobs_owner",
            "telegram_user_id",
            "extension",
            "action",
            "created_at",
        ),
        Index("ix_extension_jobs_state", "state"),
    )

    id: Mapped[str] = mapped_column(
        String(32), primary_key=True, default=lambda: uuid.uuid4().hex
    )
    extension: Mapped[str] = mapped_column(String(32))
    action: Mapped[str] = mapped_column(String(32))
    telegram_user_id: Mapped[int] = mapped_column(TELEGRAM_ID)
    # track | album | request; NULL = the action has no target
    target_kind: Mapped[str | None] = mapped_column(String(16), default=None)
    target_id: Mapped[str | None] = mapped_column(String, default=None)
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # running | done | failed
    state: Mapped[str] = mapped_column(String(16), default="running")
    progress: Mapped[int | None] = mapped_column(default=None)
    note: Mapped[str | None] = mapped_column(String, default=None)
    # message, data, open (app.remote.protocol.Result)
    result: Mapped[dict[str, Any] | None] = mapped_column(
        JSON(none_as_null=True), default=None
    )
    error_code: Mapped[str | None] = mapped_column(String, default=None)
    # bot | mini_app
    origin: Mapped[str] = mapped_column(String(16))
    # whether its end is told in the bot
    notify: Mapped[bool] = mapped_column(Boolean, default=False)
    # without a report for this long the job has failed
    timeout_seconds: Mapped[int] = mapped_column()
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)


class Artist(Base):
    """An artist as MusicBrainz, Wikipedia and ListenBrainz describe them."""

    __tablename__ = "artists"

    mbid: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String)
    disambiguation: Mapped[str | None] = mapped_column(String, default=None)
    country: Mapped[str | None] = mapped_column(String, default=None)
    # names, the most voted first
    genres: Mapped[list[str] | None] = mapped_column(JSON, default=None)
    # addresses of the artist's pages elsewhere
    links: Mapped[list[str] | None] = mapped_column(JSON, default=None)
    wikidata_id: Mapped[str | None] = mapped_column(String, default=None)
    # [{"name", "mbid"}], the closest first
    similar: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, default=None)
    # when each part was read; NULL = never
    profile_at: Mapped[str | None] = mapped_column(String, default=None)
    similar_at: Mapped[str | None] = mapped_column(String, default=None)
    releases_at: Mapped[str | None] = mapped_column(String, default=None)


class ArtistName(Base):
    """Which artist a (folded) name of the library is; NULL = nobody certain."""

    __tablename__ = "artist_names"

    name_key: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    mbid: Mapped[str | None] = mapped_column(String(36), default=None)
    checked_at: Mapped[str] = mapped_column(String)


class ArtistBiography(Base):
    """The introduction of a Wikipedia article; NULL text = no article."""

    __tablename__ = "artist_biographies"

    mbid: Mapped[str] = mapped_column(String(36), primary_key=True)
    language: Mapped[str] = mapped_column(String, primary_key=True)
    text: Mapped[str | None] = mapped_column(Text, default=None)
    url: Mapped[str | None] = mapped_column(String, default=None)
    fetched_at: Mapped[str] = mapped_column(String)


class SimilarTracks(Base):
    """The tracks people hear together with one, as ListenBrainz knows them."""

    __tablename__ = "similar_tracks"

    # folded artist and title
    track_key: Mapped[str] = mapped_column(String, primary_key=True)
    # [{"artist", "title", "recording_id", "cover"}], the closest first
    items: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[str] = mapped_column(String)


class CachedLyrics(Base):
    """What the lyrics search answered for a track; the names are folded."""

    __tablename__ = "lyrics_cache"

    artist_key: Mapped[str] = mapped_column(String, primary_key=True)
    title_key: Mapped[str] = mapped_column(String, primary_key=True)
    album_key: Mapped[str] = mapped_column(String, primary_key=True)
    # whole seconds; tells two recordings of one name apart
    duration: Mapped[int | None] = mapped_column(default=None)
    # synced | plain | none
    kind: Mapped[str] = mapped_column(String(8))
    text: Mapped[str | None] = mapped_column(Text, default=None)
    provider: Mapped[str | None] = mapped_column(String, default=None)
    fetched_at: Mapped[str] = mapped_column(String)


class CachedTranslation(Base):
    """An accepted answer of the model, by the hash of its request."""

    __tablename__ = "llm_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    model: Mapped[str] = mapped_column(String)
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String)


class ArtistRelease(Base):
    """An album, EP or single of an artist; a joint one has a row for each."""

    __tablename__ = "artist_releases"

    mbid: Mapped[str] = mapped_column(String(36), primary_key=True)
    release_group: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String)
    type: Mapped[str] = mapped_column(String)
    first_release_date: Mapped[str | None] = mapped_column(String, default=None)


class ServerState(Base):
    """A small value the server keeps over restarts."""

    __tablename__ = "server_state"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, nullable=True, default=None)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)


class InboxFile(Base):
    """A file of the inbox an import met, and what became of it."""

    __tablename__ = "inbox_files"

    path: Mapped[str] = mapped_column(String, primary_key=True)
    size: Mapped[int] = mapped_column(BigInteger)
    modified_ns: Mapped[int] = mapped_column(BigInteger)
    outcome: Mapped[str] = mapped_column(String(16))
    seen_at: Mapped[str] = mapped_column(String)


class GlossaryTerm(Base):
    """How a word of an artist's songs is translated to one language."""

    __tablename__ = "glossary_terms"
    __table_args__ = (
        UniqueConstraint(
            "artist_key", "language", "original_key", name="uq_glossary_terms_original"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # folded names: one artist and one word are written in many ways
    artist_key: Mapped[str] = mapped_column(String)
    artist_name: Mapped[str] = mapped_column(String)
    language: Mapped[str] = mapped_column(String(10))
    original_key: Mapped[str] = mapped_column(String)
    original: Mapped[str] = mapped_column(String)
    translation: Mapped[str] = mapped_column(String)
    note: Mapped[str | None] = mapped_column(String, default=None)
    # who wrote it last
    telegram_user_id: Mapped[int] = mapped_column(TELEGRAM_ID)
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)


class ServerUser(Base):
    """Somebody the server has met.

    A row gives access only with ``joined_at``; the people of ``.env`` have a
    row for their name and limits.
    """

    __tablename__ = "server_users"

    telegram_user_id: Mapped[int] = mapped_column(
        TELEGRAM_ID, primary_key=True, autoincrement=False
    )
    name: Mapped[str | None] = mapped_column(String, default=None)
    username: Mapped[str | None] = mapped_column(String, default=None)
    # when an invitation was accepted
    joined_at: Mapped[str | None] = mapped_column(String, default=None)
    invited_by: Mapped[int | None] = mapped_column(TELEGRAM_ID, default=None)
    # NULL = the limit of the server, 0 = none
    max_requests_per_day: Mapped[int | None] = mapped_column(default=None)
    max_active_requests: Mapped[int | None] = mapped_column(default=None)
    max_llm_tokens_per_day: Mapped[int | None] = mapped_column(default=None)
    updated_at: Mapped[str] = mapped_column(String, default=_utc_now)


class Device(Base):
    """Where somebody is signed in outside Telegram; one session each."""

    __tablename__ = "devices"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_devices_token_hash"),
        Index("ix_devices_telegram_user_id", "telegram_user_id"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    telegram_user_id: Mapped[int] = mapped_column(TELEGRAM_ID)
    name: Mapped[str] = mapped_column(String(64))
    # browser | program | android
    kind: Mapped[str] = mapped_column(String(16))
    # SHA-256 of the token
    token_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[str] = mapped_column(String)
    # to the hour
    last_seen_at: Mapped[str] = mapped_column(String)
    last_address: Mapped[str | None] = mapped_column(String(64), default=None)


class DeviceCode(Base):
    """A code that signs one device in; gone once it was used."""

    __tablename__ = "device_codes"

    # SHA-256 of the code
    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    telegram_user_id: Mapped[int] = mapped_column(TELEGRAM_ID)
    expires_at: Mapped[str] = mapped_column(String)


class LlmUsage(Base):
    """What the language model did for one person on one day (in ``TZ``)."""

    __tablename__ = "llm_usage"

    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    telegram_user_id: Mapped[int] = mapped_column(
        TELEGRAM_ID, primary_key=True, autoincrement=False
    )
    calls: Mapped[int] = mapped_column(default=0)
    tokens: Mapped[int] = mapped_column(default=0)


class LlmCall(Base):
    """One answered call to the language model."""

    __tablename__ = "llm_calls"
    __table_args__ = (Index("ix_llm_calls_day", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    # in TZ
    day: Mapped[str] = mapped_column(String(10))
    # no foreign keys: the cost stays when the request is gone
    telegram_user_id: Mapped[int | None] = mapped_column(TELEGRAM_ID)
    request_id: Mapped[str | None] = mapped_column(String)
    track_id: Mapped[int | None]
    # the module whose container asked
    extension: Mapped[str | None] = mapped_column(String)
    model: Mapped[str] = mapped_column(String)
    prompt_tokens: Mapped[int]
    completion_tokens: Mapped[int]
    # by the prices of that moment; None = they were not set
    cost_usd: Mapped[float | None] = mapped_column(Float)


class HeldNotification(Base):
    """A message that waits for the end of a person's quiet hours."""

    __tablename__ = "held_notifications"

    telegram_user_id: Mapped[int] = mapped_column(
        TELEGRAM_ID, primary_key=True, autoincrement=False
    )
    # what the message is about; only the last one of each is kept
    request_id: Mapped[str] = mapped_column(String, primary_key=True)
    type: Mapped[str] = mapped_column(String)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    held_at: Mapped[str] = mapped_column(String, default=_utc_now)


class Invitation(Base):
    """A link that gives one person access."""

    __tablename__ = "invitations"
    __table_args__ = (UniqueConstraint("token_hash", name="uq_invitations_token_hash"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # SHA-256 of the token; the token itself is never stored
    token_hash: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[int] = mapped_column(TELEGRAM_ID)
    created_at: Mapped[str] = mapped_column(String, default=_utc_now)
    expires_at: Mapped[str] = mapped_column(String)
    used_by: Mapped[int | None] = mapped_column(TELEGRAM_ID, default=None)
    used_at: Mapped[str | None] = mapped_column(String, default=None)
    revoked_at: Mapped[str | None] = mapped_column(String, default=None)
