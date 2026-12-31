"""Bodies of the trimming endpoints (:mod:`app.api.v1.trim`)."""

from __future__ import annotations

from pydantic import BaseModel, Field

# a day: nothing a person listens to as one track is longer
_LONGEST_MS = 24 * 3600 * 1000


class TrackTrimOffer(BaseModel):
    """What a track's page says about trimming it."""

    track_id: int
    # long silence worth cutting off; null = there is none
    leading_ms: int | None = None
    trailing_ms: int | None = None


class WaveformResponse(BaseModel):
    """The exact length of a track and its loudest sample per part, 0–100."""

    duration_ms: int
    peaks: list[int]


class TrimBody(BaseModel):
    """The part to keep, chosen while the track was ``duration_ms`` long."""

    start_ms: int = Field(ge=0, le=_LONGEST_MS)
    end_ms: int = Field(gt=0, le=_LONGEST_MS)
    duration_ms: int = Field(gt=0, le=_LONGEST_MS)


class TrimResult(BaseModel):
    """What a trim did."""

    duration_ms: int
    removed_ms: int
    lyrics_moved: bool


class SilentTrack(BaseModel):
    """A track with long silence at an end."""

    track_id: int
    title: str
    artist: str | None = None
    album: str | None = None
    leading_ms: int
    trailing_ms: int


class SilentTracksResponse(BaseModel):
    """Response of ``GET /api/v1/tma/silence``."""

    items: list[SilentTrack]


class RequestTrimResult(BaseModel):
    """What trimming the silence of a request's tracks did."""

    tracks: int
    removed_ms: int
    # titles of the tracks that could not be trimmed: they are as they were
    failed: list[str] = Field(default_factory=list)
