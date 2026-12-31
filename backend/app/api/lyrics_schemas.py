"""Request/response models: lyrics, their translation and the glossary."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

_RETRANSLATE_MODES = ("translated", "bilingual")


class RetranslateRequest(BaseModel):
    """Body of the lyrics re-run endpoints.

    Accepted by ``POST /api/v1/requests/{id}/retranslate`` and by
    ``POST /api/v1/requests/{id}/tracks/{track_number}/retry-lyrics`` with
    identical semantics. ``telegram_user_id`` identifies the acting user and
    is checked against the request row's owner. The overrides are optional:
    omitted values fall back to the currently configured global settings and
    are never persisted to them.
    """

    telegram_user_id: int
    target_language: str | None = None
    mode: str | None = None
    force: bool = False
    # only these of the request's tracks, by the id of their row; the one-track
    # endpoint and a playlist take no notice of it
    tracks: list[int] | None = Field(default=None, min_length=1, max_length=500)
    # the one-track endpoint: also when a user corrected the lyrics by hand
    replace_edited: bool = False

    @model_validator(mode="after")
    def _validate_overrides(self) -> RetranslateRequest:
        if self.target_language is not None:
            stripped = self.target_language.strip()
            if not stripped or len(stripped) > 10:
                raise ValueError(
                    "target_language must be a non-empty string of at most 10 characters"
                )
            self.target_language = stripped
        if self.mode is not None and self.mode not in _RETRANSLATE_MODES:
            raise ValueError("mode must be one of: translated, bilingual")
        return self


class RetranslateResponse(BaseModel):
    """Acknowledgement returned after a retranslate run is scheduled."""

    request_id: str
    status: str
    reprocessed_tracks: int
    skipped_tracks: int
    # of the skipped ones: a user corrected their lyrics
    edited_tracks: int = 0


class RetryLyricsResponse(BaseModel):
    """Acknowledgement returned after a single-track retry is scheduled."""

    request_id: str
    track_id: int
    track_number: int
    status: str


class TrackLyricsPreviewResponse(BaseModel):
    """Current lyrics content of one track (capped preview).

    ``content`` holds at most ``LYRICS_PREVIEW_MAX_LINES`` non-empty lines of
    the file at ``lyrics_file_path`` — whatever the pipeline wrote last
    (translation or original). ``content_truncated`` reports whether more
    non-empty lines follow.
    """

    track_id: int
    track_number: int | None = None
    title: str
    lyrics_status: str
    lyrics_kind: str | None = None
    source_language: str | None = None
    lyrics_file_path: str | None = None
    content: str
    content_truncated: bool = False


class GlossaryArtistItem(BaseModel):
    """An artist with terms, in all languages together."""

    key: str
    name: str
    terms: int


class GlossaryResponse(BaseModel):
    """Who has terms."""

    artists: list[GlossaryArtistItem]


class GlossaryTermItem(BaseModel):
    """How a word of an artist's songs is translated."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    original: str
    translation: str
    note: str | None = None


class GlossaryTermEdit(BaseModel):
    """Body of ``PUT /api/v1/tma/glossary/terms``."""

    artist: str
    language: str
    original: str
    translation: str
    note: str | None = None
    # the term being changed; without it the one with this original, or a new one
    id: int | None = None


class GlossaryTermSaved(BaseModel):
    """The term as it is kept."""

    term: GlossaryTermItem
    # translated songs with it: a new translation would apply it
    affected: int


class GlossaryHint(BaseModel):
    """A line several songs share, with its different translations."""

    original: str
    translations: list[str]
    songs: int


class TrackLyricsLine(BaseModel):
    """A line of the lyrics; empty between verses."""

    # null in plain lyrics
    time_ms: int | None = None
    text: str
    # null in a file with one language
    translation: str | None = None
    # what a correction names; the same for a line sung several times
    index: int


class TmaTrackLyricsResponse(BaseModel):
    """Response of ``GET /api/v1/tma/tracks/{song_id}/lyrics``.

    ``status`` is null when no request knows the track; ``lines`` is empty
    without a lyrics file.
    """

    status: str | None = None
    kind: Literal["synced", "plain"] | None = None
    # ISO 639-1 code of the original
    source_language: str | None = None
    lines: list[TrackLyricsLine] = []
    # names this content of the file
    version: str | None = None
    editable: bool = False
    # a user corrected a line of it
    edited: bool = False
    # its lines are ``Original / Translated``
    bilingual: bool = False


class LyricsLineEdit(BaseModel):
    """Body of ``PATCH /api/v1/tma/tracks/{song_id}/lyrics``."""

    version: str
    index: int = Field(ge=0)
    text: str
    # only in a file with two languages
    translation: str | None = None


class TmaRetranslateRequest(BaseModel):
    """Body of ``POST /api/v1/tma/requests/{id}/retranslate``."""

    model_config = ConfigDict(extra="forbid")

    # one-off target language; omitted = the user's own setting
    language: str | None = Field(default=None, min_length=2, max_length=10)
    # also what is translated already
    force: bool = False
    # only these tracks (`track_id` of the album's songs); omitted = all
    tracks: list[int] | None = Field(default=None, min_length=1, max_length=500)
    # the one-track endpoint: also when a user corrected the lyrics by hand
    replace_edited: bool = False


class CacheClearedResponse(BaseModel):
    """How many entries an emptied cache had."""

    removed: int
