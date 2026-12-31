"""Which tracks the library already has, asked by artist and title."""

from __future__ import annotations

import asyncio
import re
import time
from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

from app.core.navidrome_client import NavidromeClient
from app.library.editions import edition_title, release_title, same_release
from app.library.names import fold, names_match, transliterated

TTL_SECONDS = 60.0
_AT_ONCE = 4
_MAX_CACHED = 1000
# what separates the first artist from the guests
_GUESTS = re.compile(
    r"\s*(?:[(\[]?\b(?:feat|ft|featuring)\b\.?|,|;|\s&\s|\s/\s|\s[xх]\s).*$",
    re.IGNORECASE,
)

Pair = tuple[str, str]


class OwnedTrack(NamedTuple):
    """A song of the library and its album."""

    song_id: str
    album_id: str


def first_artist(name: str) -> str:
    return _GUESTS.sub("", name).strip() or name


def plain_title(title: str) -> str:
    """The title without its edition and guests: «Song (feat. X) - Remastered»."""
    return edition_title(
        re.sub(r"\s*[(\[](?:feat|ft)\b.*?[)\]]", "", title, flags=re.I)
    )


def same_track(left: Pair, right: Pair) -> bool:
    """Whether two (artist, title) pairs name one recording."""
    if not names_match(plain_title(left[1]), plain_title(right[1])):
        return False
    return names_match(left[0], right[0], fuzzy=True) or names_match(
        first_artist(left[0]), first_artist(right[0]), fuzzy=True
    )


class LibraryLookup:
    """Finds tracks of the library by their names."""

    def __init__(
        self,
        navidrome: NavidromeClient,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._navidrome = navidrome
        self._clock = clock
        self._known: dict[tuple[str, ...], tuple[float, OwnedTrack | None]] = {}
        self._limiter = asyncio.Semaphore(_AT_ONCE)

    async def find(self, tracks: Sequence[Pair]) -> list[str | None]:
        """The id of an album with each track, ``None`` for one not owned.

        Raises:
            ExternalServiceError: Navidrome does not answer.
        """
        found = await self.find_songs(tracks)
        return [owned.album_id if owned else None for owned in found]

    async def find_songs(
        self, tracks: Sequence[Pair], albums: Sequence[str | None] | None = None
    ) -> list[OwnedTrack | None]:
        """The song of each track with its album; raises like :meth:`find`.

        ``albums`` names the album each track is preferred from when the
        library has it on several.
        """
        named = albums if albums is not None else [None] * len(tracks)
        now = self._clock()
        self._known = {k: v for k, v in self._known.items() if v[0] > now}
        return list(
            await asyncio.gather(
                *(self._one(t, a) for t, a in zip(tracks, named, strict=True))
            )
        )

    async def find_album(self, artist: str, title: str, tracks: int = 0) -> str | None:
        """The id of an album of these names with at least so many tracks.

        Raises:
            ExternalServiceError: Navidrome does not answer.
        """
        query = f"{first_artist(artist)} {release_title(title)}"
        for text in (query, transliterated(query)):
            if not text:
                continue
            async with self._limiter:
                result = await self._navidrome.search3(text)
            for album in result.get("album") or []:
                name = str(album.get("name") or album.get("title") or "")
                if (
                    same_release(title, name)
                    and names_match(
                        first_artist(artist),
                        first_artist(str(album.get("artist") or "")),
                        fuzzy=True,
                    )
                    and int(album.get("songCount") or 0) >= tracks
                ):
                    return str(album["id"])
        return None

    async def _one(self, track: Pair, album: str | None) -> OwnedTrack | None:
        names = (fold(track[0]), fold(track[1]))
        if not all(names):
            return None
        key = (*names, fold(album or ""))
        async with self._limiter:
            if key in self._known:
                return self._known[key][1]
            owned = await self._search(track, album)
        if len(self._known) < _MAX_CACHED:
            self._known[key] = (self._clock() + TTL_SECONDS, owned)
        return owned

    async def _search(self, track: Pair, album: str | None) -> OwnedTrack | None:
        query = f"{first_artist(track[0])} {plain_title(track[1])}"
        # a library may spell the names in the other script
        for text in (query, transliterated(query)):
            if not text:
                continue
            result = await self._navidrome.search3(text)
            songs = [
                song
                for song in result.get("song") or []
                if song.get("albumId") and same_track(track, _names(song))
            ]
            if songs:
                song = next((s for s in songs if _is_from(s, album)), songs[0])
                return OwnedTrack(str(song.get("id") or ""), str(song["albumId"]))
        return None


def _is_from(song: dict[str, Any], album: str | None) -> bool:
    return bool(album) and same_release(str(album), str(song.get("album") or ""))


def _names(song: dict[str, Any]) -> Pair:
    return str(song.get("artist") or ""), str(song.get("title") or "")
