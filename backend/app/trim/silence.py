"""How much of a track's silence is worth cutting off."""

from __future__ import annotations

from typing import NamedTuple

# what stays of the silence, so that a song neither starts nor ends abruptly
KEPT_AT_START_MS = 500
KEPT_AT_END_MS = 1000
#: Less than this is never left of a track.
SHORTEST_MS = 5000


class Span(NamedTuple):
    """The part of a track that is kept."""

    start_ms: int
    end_ms: int


def span_without_silence(
    duration_ms: int, leading_ms: int, trailing_ms: int, longer_than_ms: int
) -> Span | None:
    """The track without its long silence; ``None``: there is none.

    A track that is silent as a whole has nothing to keep.
    """
    if longer_than_ms <= 0:
        return None
    start, end = 0, duration_ms
    if leading_ms > longer_than_ms:
        start = max(0, leading_ms - KEPT_AT_START_MS)
    if trailing_ms > longer_than_ms:
        end = min(duration_ms, duration_ms - trailing_ms + KEPT_AT_END_MS)
    if (start, end) == (0, duration_ms) or end - start < SHORTEST_MS:
        return None
    return Span(start, end)
