"""Lyrics the search found before, shared by all users.

One row per folded ``(artist, title, album)``: synced lyrics, plain lyrics
or "nothing found". Found lyrics count for ``LYRICS_CACHE_TTL_DAYS``, a
search that found nothing for one day; a search that failed is never stored.
A row whose length differs from the asked one by more than
:data:`DURATION_TOLERANCE` seconds is another recording and does not count.

The cache is a convenience: a database error is logged and the search runs
as if there were no cache.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.db.models import CachedLyrics
from app.library.names import fold

logger = logging.getLogger(__name__)

DURATION_TOLERANCE = 10
NOTHING_TTL = timedelta(days=1)
CLEANUP_INTERVAL_SECONDS = 24 * 3600.0
CLEANUP_TASK = "cache:cleanup"


class CacheUse(StrEnum):
    """What of the cache a search may answer with."""

    # whatever is stored
    ANY = "any"
    # stored lyrics, but a stored "nothing" is searched again
    FOUND = "found"
    # search again; the answer replaces the stored one
    SKIP = "skip"


class LyricsCache:
    """The table ``lyrics_cache`` with its lifetimes."""

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], ttl_days: int
    ) -> None:
        """``ttl_days`` = 0 switches the cache off."""
        self._session_factory = session_factory
        self._ttl = timedelta(days=ttl_days)

    @property
    def enabled(self) -> bool:
        return self._ttl > timedelta(0)

    async def find(
        self, artist: str, title: str, album: str, duration: int | None
    ) -> CachedLyrics | None:
        """The stored answer for a track, while it still counts."""
        if not self.enabled:
            return None
        try:
            async with self._session_factory() as session:
                row = await repository.get_cached_lyrics(
                    session, fold(artist), fold(title), fold(album)
                )
        except SQLAlchemyError:
            logger.warning("lyrics cache: could not be read", exc_info=True)
            return None
        if row is None or not _same_length(row.duration, duration):
            return None
        lifetime = NOTHING_TTL if row.kind == repository.LYRICS_NOTHING else self._ttl
        return row if row.fetched_at >= _before(lifetime) else None

    async def store(
        self,
        artist: str,
        title: str,
        album: str,
        duration: int | None,
        *,
        kind: str,
        text: str | None = None,
        provider: str | None = None,
    ) -> None:
        """Remember what the search answered for a track."""
        if not self.enabled or not fold(title):
            return
        entry = CachedLyrics(
            artist_key=fold(artist),
            title_key=fold(title),
            album_key=fold(album),
            duration=duration,
            kind=kind,
            text=text,
            provider=provider,
            fetched_at=_before(timedelta(0)),
        )
        try:
            async with self._session_factory() as session:
                await repository.save_cached_lyrics(session, entry)
        except SQLAlchemyError:
            logger.warning("lyrics cache: could not be written", exc_info=True)

    async def clear(self) -> int:
        """Forget everything; how many rows there were."""
        async with self._session_factory() as session:
            return await repository.clear_cached_lyrics(session)

    async def prune(self) -> int:
        """Delete the rows that no longer count; how many."""
        async with self._session_factory() as session:
            return await repository.prune_cached_lyrics(
                session,
                found_before=_before(self._ttl),
                nothing_before=_before(NOTHING_TTL),
            )

    async def run(self) -> None:
        """Delete the outdated rows once a day."""
        while True:
            try:
                removed = await self.prune()
                logger.info("lyrics cache: %d outdated rows deleted", removed)
            except SQLAlchemyError:
                logger.exception("lyrics cache: cleanup failed")
            await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


def _before(age: timedelta) -> str:
    """The moment ``age`` ago as the database writes moments."""
    return (datetime.now(UTC) - age).isoformat()


def _same_length(stored: int | None, asked: int | None) -> bool:
    if stored is None or asked is None:
        return True
    return abs(stored - asked) <= DURATION_TOLERANCE
