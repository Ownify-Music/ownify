"""Bodies of the singing-along endpoints (:mod:`app.api.v1.singalong`)."""

from __future__ import annotations

from pydantic import BaseModel


class TrackSingalong(BaseModel):
    """What a track's page says about singing along."""

    # the lyrics have the time of every word
    words: bool
    # there is a copy without the voice
    instrumental: bool
    # by this user
    may_remove: bool


class SungWord(BaseModel):
    """A word, or a sign of a script without spaces; the space after it included."""

    start_ms: int
    end_ms: int
    text: str


class SungLine(BaseModel):
    """A line and what stands under it: its translation or its reading."""

    time_ms: int
    text: str
    # empty: the line has no times of its words
    words: list[SungWord]
    second: str | None = None


class SungLinesResponse(BaseModel):
    """Response of ``GET /api/v1/tma/tracks/{song_id}/words``."""

    lines: list[SungLine]
