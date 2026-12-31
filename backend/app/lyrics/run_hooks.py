"""What extensions add to a lyrics run.

A lyrics run works on records snapshotted from the request's track rows.
Two kinds of contributions shape them:

- a :class:`TrackLister` (at most one) completes the records before the run
  — file paths the import did not record, which tracks are wanted — and
  says how many album tracks never arrived;
- every :class:`LyricsSource` may put a reference to its own lyrics on a
  record (``record[SOURCE_KEY] = (source, track_id)``) and is asked for
  those lyrics before the core providers.

Without contributions a run uses the records as they are and asks the core
providers only.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from app.lyrics.lyrics_provider import LyricsResult

# the record key of a source reference: ``(source name, its track id)``
SOURCE_KEY = "source"
# the record key of the "translate automatically" choice (False = only by re-run)
WANTED_KEY = "wanted"


class TrackLister(Protocol):
    """Completes a run's records and measures what did not arrive."""

    async def prepare(
        self, request: Any, records: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """The records of the run, completed (may return new records)."""

    def missing_tracks(self, request: Any) -> int:
        """Album tracks that were expected but never arrived; ``0`` if unknown."""


class LyricsSource(Protocol):
    """A place a track's lyrics may come from before the core providers."""

    async def assign(self, request: Any, records: Sequence[dict[str, Any]]) -> int:
        """Put ``SOURCE_KEY`` on the records it can serve; return how many."""

    async def fetch(self, reference: tuple[str, str]) -> LyricsResult | None:
        """The lyrics of a reference it assigned, or ``None``."""
