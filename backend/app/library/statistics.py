"""The library in numbers: ``/stats`` of the bot, the Library tile of the Mini App.

Three sources, each of which may fail on its own and then leaves its parts
``None``: the catalog (Navidrome) counts artists, albums, tracks and genres;
the disk gives the size of the audio files; the track rows tell how their
lyrics came out. The catalog is asked every time. The disk and the rows are
read at most once an hour, and again after a request has finished.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.lyrics_statuses import (
    LYRICS_INSTRUMENTAL,
    LYRICS_PLAIN,
    LYRICS_SYNCED,
    TRANSLATED_STATUSES,
)
from app.db.models import Request, Track
from app.db.statuses import COMPLETED_STATES
from app.library.audio_files import AUDIO_SUFFIXES
from app.library.service import LibraryService

logger = logging.getLogger(__name__)

FILES_TTL_SECONDS = 3600.0
# requests finish one after another during a scan of the library
FILES_MIN_SECONDS = 60.0
TOP_GENRES = 5


@dataclass(frozen=True)
class _Files:
    """What the disk and the track rows say."""

    size_bytes: int | None
    lyrics: dict[str, int] | None
    coverage: dict[str, Any] | None


class LibraryStatistics:
    """Numbers about the whole library."""

    def __init__(
        self,
        library: LibraryService,
        session_factory: async_sessionmaker[AsyncSession],
        music_dir: Path,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._library = library
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._clock = clock
        self._lock = asyncio.Lock()
        self._files: _Files | None = None
        self._read_at = 0.0
        self._stamp: Any = None

    def refresh(self) -> None:
        """Read the files again next time: something was deleted."""
        self._files = None

    async def read(self) -> dict[str, Any]:
        """Every number; ``None`` for what could not be read."""
        counts, genres, files = await asyncio.gather(
            self._counts(), self._top_genres(), self._known_files()
        )
        return {
            **counts,
            "size_bytes": files.size_bytes,
            "lyrics": files.lyrics,
            "genres": genres,
        }

    async def lyrics_coverage(self) -> dict[str, Any] | None:
        """What of the library has lyrics, and who had them."""
        return (await self._known_files()).coverage

    async def _counts(self) -> dict[str, int | None]:
        try:
            return {**await self._library.get_stats()}
        except Exception as error:  # noqa: BLE001 - the other parts still count
            logger.warning("library statistics: no counts: %s", error)
            return {"artists": None, "albums": None, "tracks": None}

    async def _top_genres(self) -> list[dict[str, Any]] | None:
        try:
            genres = await self._library.list_genres()
        except Exception as error:  # noqa: BLE001 - see _counts()
            logger.warning("library statistics: no genres: %s", error)
            return None
        # a stable sort: genres of one size stay in the order of their names
        largest = sorted(genres, key=lambda genre: -genre["tracks"])[:TOP_GENRES]
        return [dict(genre) for genre in largest]

    async def _known_files(self) -> _Files:
        async with self._lock:
            stamp = await self._finished_requests()
            age = self._clock() - self._read_at
            if (
                self._files is None
                or age >= FILES_TTL_SECONDS
                or (stamp != self._stamp and age >= FILES_MIN_SECONDS)
            ):
                self._files = await self._read_files()
                self._read_at = self._clock()
                self._stamp = stamp
            return self._files

    async def _finished_requests(self) -> Any:
        """Changes whenever a request finishes or a finished one goes."""
        try:
            async with self._session_factory() as session:
                row = await session.execute(
                    select(func.count(), func.max(Request.updated_at)).where(
                        Request.status.in_(COMPLETED_STATES)
                    )
                )
                return tuple(row.one())
        except Exception:  # noqa: BLE001 - see _counts()
            logger.exception("library statistics: the requests cannot be read")
            return self._stamp

    async def _read_files(self) -> _Files:
        try:
            sizes = await asyncio.to_thread(audio_sizes, self._music_dir)
        except OSError as error:
            logger.warning("library statistics: no size: %s", error)
            sizes = None
        try:
            lyrics, coverage = await self._count_lyrics(sizes)
        except Exception:  # noqa: BLE001 - see _counts()
            logger.exception("library statistics: the tracks cannot be read")
            lyrics = coverage = None
        size = sum(sizes.values()) if sizes is not None else None
        return _Files(size, lyrics, coverage)

    async def _count_lyrics(
        self, sizes: dict[str, int] | None
    ) -> tuple[dict[str, int], dict[str, Any]]:
        """Lyrics of the files that are still there, each file counted once.

        Several requests may own one file: the latest that has dealt with its
        lyrics speaks for it.
        """
        async with self._session_factory() as session:
            rows = await session.execute(
                select(
                    Track.file_path,
                    Track.lyrics_status,
                    Track.lyrics_kind,
                    Track.lyrics_provider,
                )
                .where(Track.file_path.is_not(None), Track.lyrics_status != "pending")
                .order_by(Track.id)
            )
            latest = {os.path.normpath(path): row for path, *row in rows}
        found: Counter[str] = Counter()
        providers: Counter[str] = Counter()
        total = 0
        for path, (status, kind, provider) in latest.items():
            if sizes is not None and path not in sizes:
                continue
            total += 1
            if status in TRANSLATED_STATUSES:
                found["translated"] += 1
            if status == LYRICS_INSTRUMENTAL:
                found["instrumental"] += 1
            elif kind in (LYRICS_SYNCED, LYRICS_PLAIN):
                found[kind] += 1
                # lyrics that lay beside the file have no provider
                if provider and provider != "unknown":
                    providers[provider] += 1
        lyrics = {
            name: found[name]
            for name in ("translated", "synced", "plain", "instrumental")
        }
        covered = found["synced"] + found["plain"] + found["instrumental"]
        coverage = {
            "tracks": total,
            **lyrics,
            "missing": total - covered,
            "providers": [
                {"name": name, "tracks": count}
                for name, count in sorted(
                    providers.items(), key=lambda item: (-item[1], item[0])
                )
            ],
        }
        return lyrics, coverage


def audio_sizes(music_dir: Path) -> dict[str, int]:
    """Path → size of every audio file under ``music_dir``, hidden ones skipped.

    A file that vanishes meanwhile is left out; a folder that is not there
    raises ``OSError``.
    """
    os.stat(music_dir)
    sizes: dict[str, int] = {}
    for root, dirs, files in os.walk(music_dir):
        dirs[:] = [name for name in dirs if not name.startswith(".")]
        for name in files:
            if (
                name.startswith(".")
                or os.path.splitext(name)[1].lower() not in AUDIO_SUFFIXES
            ):
                continue
            path = os.path.normpath(os.path.join(root, name))
            try:
                sizes[path] = os.stat(path).st_size
            except OSError:
                continue
    return sizes
