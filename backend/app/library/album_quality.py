"""Quality of the library's albums, known from the requests that filled it.

Navidrome's album list carries no format, but every request stores the
quality of the files it brought. :class:`AlbumQualityIndex` maps an album
(folded artist and name) to its requests; it is rebuilt when a request
changes. It also finds the album a request produced.

Nothing here may fail a page: when the database or Navidrome does not answer
the index is empty and the album simply has no quality.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, NamedTuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Request, Track
from app.library.names import fold

logger = logging.getLogger(__name__)

QualityClass = Literal["hires", "lossless", "lossy"]
AlbumKey = tuple[str, str]

_DEPTH_AND_RATE = re.compile(r"(\d+)/(\d+(?:\.\d+)?)$")
_CD_DEPTH = 16
_BASE_RATE_KHZ = 48.0

ENTRIES_TTL_SECONDS = 60.0


def album_key(artist: object, album: object) -> AlbumKey | None:
    """The key of an album; ``None`` when either name is missing."""
    key = (fold(artist), fold(album))
    return key if all(key) else None


def quality_class(label: str | None, lossy: bool) -> QualityClass | None:
    """The class of a quality label: ``FLAC 24/96`` is ``hires``."""
    if lossy:
        return "lossy"
    if not label:
        return None
    found = _DEPTH_AND_RATE.search(label)
    if found and (
        int(found.group(1)) > _CD_DEPTH or float(found.group(2)) > _BASE_RATE_KHZ
    ):
        return "hires"
    return "lossless"


@dataclass
class AlbumRecord:
    """What the requests say about one album."""

    quality: QualityClass | None
    format: str | None
    # played without a gap; None = not checked
    gapless: bool | None = None
    # every finished request of the album, the main one first
    request_ids: list[str] = field(default_factory=list)


class LibraryEntry(NamedTuple):
    """An album of the library: its id in the catalog and its cover."""

    id: str | None
    cover_art_id: str | None


class AlbumQualityIndex:
    """Albums by their folded names, built from the finished requests."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._stamp: Any = None
        self._albums: Mapping[AlbumKey, AlbumRecord] = {}
        self._entries: Mapping[AlbumKey, LibraryEntry] = {}
        self._entries_until = 0.0

    async def albums(self) -> Mapping[AlbumKey, AlbumRecord]:
        """Every known album; empty when the database does not answer."""
        try:
            async with self._session_factory() as session:
                stamp = await _stamp(session)
                if stamp != self._stamp:
                    self._albums = await _read_albums(session)
                    self._stamp = stamp
        except Exception:  # noqa: BLE001 - a page must open without the index
            logger.exception("album quality index: the requests cannot be read")
            return {}
        return self._albums

    async def tracks(self, record: AlbumRecord) -> list[Track]:
        """The track rows of the album's requests, the main request's first."""
        try:
            async with self._session_factory() as session:
                rows = await session.scalars(
                    select(Track).where(Track.request_id.in_(record.request_ids))
                )
                found = list(rows)
        except Exception:  # noqa: BLE001 - see albums()
            logger.exception("album quality index: the tracks cannot be read")
            return []
        order = {request_id: i for i, request_id in enumerate(record.request_ids)}
        return sorted(found, key=lambda track: order[track.request_id])

    async def owned_request(
        self, record: AlbumRecord, telegram_user_id: int
    ) -> Request | None:
        """The album's main request among those of the user."""
        try:
            async with self._session_factory() as session:
                rows = await session.scalars(
                    select(Request).where(
                        Request.id.in_(record.request_ids),
                        Request.telegram_user_id == telegram_user_id,
                    )
                )
                by_id = {row.id: row for row in rows}
        except Exception:  # noqa: BLE001 - see albums()
            logger.exception("album quality index: the requests cannot be read")
            return None
        return next((by_id[i] for i in record.request_ids if i in by_id), None)

    async def entries(
        self, read: Callable[[], Awaitable[Mapping[AlbumKey, LibraryEntry]]]
    ) -> Mapping[AlbumKey, LibraryEntry]:
        """The library's albums by their names, read at most once a minute."""
        now = self._clock()
        if now >= self._entries_until:
            self._entries_until = now + ENTRIES_TTL_SECONDS
            try:
                self._entries = await read()
            except Exception as error:  # noqa: BLE001 - see albums()
                logger.warning("library albums cannot be read: %s", error)
        return self._entries


async def _stamp(session: AsyncSession) -> tuple[Any, ...]:
    """Changes whenever a request appears, changes or goes."""
    row = (
        await session.execute(select(func.count(), func.max(Request.updated_at)))
    ).one()
    return tuple(row)


async def _read_albums(session: AsyncSession) -> dict[AlbumKey, AlbumRecord]:
    """The albums of the requests with files, newest request first.

    A request for the album speaks for it before one for a single song.
    """
    rows = await session.execute(
        select(
            Request.id,
            Request.artist_name,
            Request.album_name,
            Request.audio_quality,
            Request.lossy,
            Request.gapless_verified,
        )
        .where(Request.audio_quality.is_not(None))
        .order_by(Request.request_type == "track", Request.created_at.desc())
    )
    albums: dict[AlbumKey, AlbumRecord] = {}
    for request_id, artist, album, label, lossy, gapless in rows:
        key = album_key(artist, album)
        if key is None:
            continue
        record = albums.setdefault(
            key, AlbumRecord(quality_class(label, bool(lossy)), label)
        )
        record.request_ids.append(request_id)
        if record.gapless is None and gapless is not None:
            record.gapless = bool(gapless)
    return albums
