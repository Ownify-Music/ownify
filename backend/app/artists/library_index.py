"""The artists of the library by name, for marking who is already there."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.core.errors import ExternalServiceError
from app.library.names import variants

logger = logging.getLogger(__name__)

_TTL = 300.0


@dataclass(frozen=True)
class LibraryArtist:
    id: str
    name: str
    album_count: int
    mbid: str | None = None


@dataclass(frozen=True)
class LibraryAlbum:
    id: str
    name: str
    tracks: int
    year: int | None = None
    cover_id: str | None = None


class LibraryIndex:
    """Navidrome's artists, read at most every five minutes."""

    def __init__(
        self, navidrome: Any, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._navidrome = navidrome
        self._clock = clock
        self._read_at: float | None = None
        self._by_name: dict[str, LibraryArtist] = {}
        self._by_mbid: dict[str, LibraryArtist] = {}

    async def by_name(self, name: str) -> LibraryArtist | None:
        """The artist under this name, in either script."""
        await self._refresh()
        forms = (self._by_name.get(form) for form in variants(name))
        return next((artist for artist in forms if artist), None)

    async def by_mbid(self, mbid: str) -> LibraryArtist | None:
        await self._refresh()
        return self._by_mbid.get(mbid)

    async def albums(self, artist_id: str) -> list[str]:
        """The titles of the artist's albums; empty when Navidrome is away."""
        return [album.name for album in await self.album_list(artist_id)]

    async def album_list(self, artist_id: str) -> list[LibraryAlbum]:
        """The artist's albums; empty when Navidrome is away."""
        try:
            artist = await self._navidrome.get_artist(artist_id)
        except ExternalServiceError as error:
            logger.info("albums of artist %s not read: %s", artist_id, error)
            return []
        return [
            LibraryAlbum(
                id=str(album.get("id") or ""),
                name=str(album["name"]),
                tracks=int(album.get("songCount") or 0),
                year=int(album.get("year") or 0) or None,
                cover_id=str(album.get("coverArt") or "") or None,
            )
            for album in artist.get("album") or []
            if album.get("name")
        ]

    def forget(self) -> None:
        """Read the list again on the next call (something was imported)."""
        self._read_at = None

    async def _refresh(self) -> None:
        now = self._clock()
        if self._read_at is not None and now - self._read_at < _TTL:
            return
        try:
            index = await self._navidrome.get_artists()
        except ExternalServiceError as error:
            logger.info("the library's artists were not read: %s", error)
            return
        artists = [
            LibraryArtist(
                id=str(item["id"]),
                name=str(item["name"]),
                album_count=int(item.get("albumCount") or 0),
                mbid=str(item.get("musicBrainzId") or "") or None,
            )
            for letter in index.get("index") or []
            for item in letter.get("artist") or []
            if item.get("id") and item.get("name")
        ]
        self._by_mbid = {artist.mbid: artist for artist in artists if artist.mbid}
        by_name: dict[str, LibraryArtist] = {}
        # the plain spellings first: a transliteration never hides a real name
        forms = [variants(artist.name) for artist in artists]
        for position in range(max((len(f) for f in forms), default=0)):
            for artist, spellings in zip(artists, forms, strict=True):
                if position < len(spellings):
                    by_name.setdefault(spellings[position], artist)
        self._by_name = by_name
        self._read_at = now
