"""Request/response models: requests, the queue and the history."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# Upper bounds for user-supplied strings (links and free-text queries): no
# real link or search phrase comes close, and the
# limits keep oversized input out of the resolver, the database and logs.
MAX_QUERY_LENGTH = 200


class TelegramMessageUpdate(BaseModel):
    """Body of ``PUT /api/v1/requests/{id}/telegram-message``.

    Re-registers the Living Status Card after the bot fell back to sending a
    new message; both coordinates are required integers.
    """

    telegram_chat_id: int
    telegram_message_id: int


class TelegramMessageUpdateResponse(BaseModel):
    """Acknowledgement returned after card coordinates are updated."""

    status: str


class RequestResponse(BaseModel):
    """Acknowledgement returned immediately after a request is accepted.

    Resolution runs in the background, so no artist / album is known yet —
    the detail endpoint reports them once resolved.
    """

    request_id: str
    status: str


class RetryRequest(BaseModel):
    """Body of ``POST /api/v1/requests/{id}/retry``.

    The card coordinates name the bot message that shows the repeated
    request from now on.
    """

    telegram_user_id: int
    telegram_chat_id: int | None = None
    telegram_message_id: int | None = None


class TmaTrackResponse(BaseModel):
    """A track as the Mini App sees it: no server filesystem paths."""

    title: str
    track_number: int | None = None
    disc_number: int | None = None
    # part of the request's wanted set (only wanted tracks are translated)
    wanted: bool = True
    lyrics_status: str
    lyrics_kind: str | None = None
    # ISO 639-1 code of the fetched lyrics; null when detection is off
    source_language: str | None = None
    # audio-analysis fields — all nullable, additive
    rg_track_gain: float | None = None
    rg_album_gain: float | None = None
    rg_track_peak: float | None = None
    rg_album_peak: float | None = None
    loudness_lufs: float | None = None
    enc_delay: int | None = None
    enc_padding: int | None = None
    leading_silence_ms: int | None = None
    trailing_silence_ms: int | None = None
    audio_analyzed_at: str | None = None
    # format of the file as read from it — all nullable, additive
    codec: str | None = None
    bit_depth: int | None = None
    sample_rate: int | None = None
    bitrate_kbps: int | None = None
    lossy: bool = False
    # where the lyrics came from (syncedlyrics, or an extension's lyrics source)
    lyrics_source: str | None = None


class TrackResponse(TmaTrackResponse):
    """A single imported track attached to a request (internal API).

    Adds the on-disk paths the bot and operators use; the TMA schema
    (:class:`TmaTrackResponse`) never carries them.
    """

    file_path: str | None = None
    lyrics_file_path: str | None = None


class RequestDetailFields(BaseModel):
    """What both request details tell, besides the tracks.

    Extensions add their fields through request views (extra fields).
    """

    model_config = ConfigDict(extra="allow")

    request_id: str
    status: str
    artist_name: str | None = None
    album_name: str | None = None
    source_type: str
    source_url: str | None = None
    # album | track — a single track or a whole album
    request_type: str = "album"
    # specific track title for track requests
    track_title: str | None = None
    # quality of the files, their lowest format, e.g. "FLAC 24/96", "AAC 256"
    audio_quality: str | None = None
    # true when the files are lossy
    lossy: bool = False
    # playlist parent link; always null until playlist fan-out lands
    parent_request_id: str | None = None
    # NULL = not analyzed; 1 = continuous album; 0 = not continuous
    gapless_verified: int | None = None
    error: str | None = None
    # problem code of the error and its params; null in rows of older versions
    error_code: str | None = None
    error_params: dict[str, Any] | None = None
    # a failed request that POST .../retry can repeat
    can_retry: bool = False
    # when the last of its files was deleted from the library
    deleted_at: str | None = None
    created_at: str
    updated_at: str
    # tracks whose lyrics were saved untranslated
    untranslated_tracks: int = 0
    # false while translation is switched off on the server
    translation_available: bool = True


class TmaRequestDetailResponse(RequestDetailFields):
    """Request detail for the Mini App (tracks without filesystem paths)."""

    # the album the request produced; null when it is not in the library
    album_id: str | None = None
    cover_art_id: str | None = None
    tracks: list[TmaTrackResponse] = Field(default_factory=list)


class RequestDetailResponse(RequestDetailFields):
    """Full request representation including its tracks (internal API)."""

    tracks: list[TrackResponse] = Field(default_factory=list)


class RequestListItem(BaseModel):
    """Compact request entry used in user history listings.

    Extensions add their fields through request views (extra fields).
    """

    model_config = ConfigDict(extra="allow")

    request_id: str
    status: str
    artist_name: str | None = None
    album_name: str | None = None
    request_type: str = "album"
    track_title: str | None = None
    # when the last of its files was deleted from the library
    deleted_at: str | None = None
    created_at: str
    # problem code of a failure and its params; null in rows of older versions
    error_code: str | None = None
    error_params: dict[str, Any] | None = None
    # a failed request that POST .../retry can repeat
    can_retry: bool = False


class RequestListResponse(BaseModel):
    """Paginated collection of a user's requests."""

    items: list[RequestListItem] = Field(default_factory=list)
    total: int = 0


class TmaQueueItem(BaseModel):
    """One non-terminal request of the live queue monitor.

    ``percent`` is best-effort in-memory data from the progress reporter —
    ``null`` when no sample has arrived or the state was lost to a restart.
    Extensions add their fields through request views (extra fields).
    """

    model_config = ConfigDict(extra="allow")

    request_id: str
    status: str
    artist_name: str | None = None
    album_name: str | None = None
    request_type: str = "album"
    # a track request's song (the card's "Artist — Track")
    track_title: str | None = None
    percent: int | None = None
    created_at: str
    error: str | None = None
    # problem code of the error and its params; null in rows of older versions
    error_code: str | None = None
    error_params: dict[str, Any] | None = None
    # cover of the album the request produced; null before the import
    cover_art_id: str | None = None


class TmaQueueResponse(BaseModel):
    """Response of ``GET /api/v1/tma/queue``."""

    items: list[TmaQueueItem] = Field(default_factory=list)


class TmaHistoryItem(BaseModel):
    """One request entry of the TMA history (same shape minus ``percent``).

    Extensions add their fields through request views (extra fields).
    """

    model_config = ConfigDict(extra="allow")

    request_id: str
    status: str
    artist_name: str | None = None
    album_name: str | None = None
    request_type: str = "album"
    track_title: str | None = None
    # when the last of its files was deleted from the library
    deleted_at: str | None = None
    created_at: str
    # problem code of a failure and its params; null in rows of older versions
    error_code: str | None = None
    error_params: dict[str, Any] | None = None
    # a failed request that POST .../retry can repeat
    can_retry: bool = False
    # cover of the album the request produced; null before the import
    cover_art_id: str | None = None


class TmaHistoryResponse(BaseModel):
    """Response of ``GET /api/v1/tma/history``."""

    items: list[TmaHistoryItem] = Field(default_factory=list)
    total: int = 0
