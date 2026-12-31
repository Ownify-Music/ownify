"""Request/response models: the page of a track and its sound."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from app.api.singalong_schemas import TrackSingalong
from app.api.trim_schemas import TrackTrimOffer


class AudioBackfillRequest(BaseModel):
    """Optional body of ``POST /api/v1/audio/backfill``.

    ``force`` re-analyzes EVERY file-backed track instead of only the ones
    without an ``audio_analyzed_at`` marker.
    """

    force: bool = False


class AudioBackfillResponse(BaseModel):
    """Acknowledgement returned after a backfill run is scheduled."""

    queued: int


class AnalyzeAudioResponse(BaseModel):
    """Acknowledgement returned after a per-request analysis is scheduled."""

    request_id: str
    tracks_queued: int


class TrackSoundResponse(BaseModel):
    """What was measured in a file; null = not known.

    ``pending``: the file waits for its analysis. ``unknown``: no request
    knows the file, only its format is told.
    """

    state: Literal["analyzed", "pending", "unknown"]
    codec: str | None = None
    bit_depth: int | None = None
    sample_rate: int | None = None
    bitrate_kbps: int | None = None
    loudness_lufs: float | None = None
    loudness_range_lu: float | None = None
    # ReplayGain in dB, peaks as linear values
    track_gain: float | None = None
    album_gain: float | None = None
    track_peak: float | None = None
    album_peak: float | None = None
    # the album plays without a gap
    gapless: bool | None = None
    # MP3 encoder delay and padding in samples
    enc_delay: int | None = None
    enc_padding: int | None = None
    leading_silence_ms: int | None = None
    trailing_silence_ms: int | None = None


class TmaTrackPageResponse(BaseModel):
    """Response of ``GET /api/v1/tma/tracks/{song_id}``."""

    id: str
    title: str | None = None
    artist: str | None = None
    artist_id: str | None = None
    album: str | None = None
    album_id: str | None = None
    cover_art_id: str | None = None
    track_number: int | None = None
    disc_number: int | None = None
    duration_ms: int | None = None
    format: str | None = None
    lossy: bool = False
    sound: TrackSoundResponse
    lyrics_status: str | None = None
    # the user's own request that brought the album
    request_id: str | None = None
    # null: the file cannot be trimmed, or not by this user
    trim: TrackTrimOffer | None = None
    # null: neither word lyrics nor a copy without the voice
    singalong: TrackSingalong | None = None


class SimilarTrackItem(BaseModel):
    """A track people hear together with another one, and where it is."""

    artist: str
    title: str
    cover_url: str | None = None
    # both set for a track of the library
    song_id: str | None = None
    album_id: str | None = None
    # the user's own running request for it
    request_id: str | None = None


class TmaSimilarTracksResponse(BaseModel):
    """Response of ``GET /api/v1/tma/tracks/{song_id}/similar``.

    ``pending``: being read, ask again in a few seconds; ``failed``: nothing
    is stored and the sources do not answer; ``off``: switched off.
    """

    state: Literal["ready", "pending", "failed", "off"]
    items: list[SimilarTrackItem] = []
