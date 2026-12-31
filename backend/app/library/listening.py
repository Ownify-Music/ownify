"""What was played lately, as Navidrome counts it.

The plays are those of the account the backend uses. Navidrome dates the last
play of an album and of a song, so the albums played last are opened until
one is older than asked.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.navidrome_client import NavidromeClient

MAX_ALBUMS = 40
_AT_ONCE = 4


@dataclass(frozen=True)
class PlayedSong:
    """A song with its number of plays ever and the moment of the last one."""

    artist: str
    title: str
    album: str | None
    plays: int
    played: datetime


def _moment(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _now() -> datetime:
    return datetime.now(UTC)


class ListeningHistory:
    """Reads the plays from Navidrome."""

    def __init__(
        self, navidrome: NavidromeClient, clock: Callable[[], datetime] = _now
    ) -> None:
        self._navidrome = navidrome
        self._clock = clock

    async def played(self, days: int, limit: int) -> list[PlayedSong]:
        """The songs played within ``days``, the most played first.

        Raises:
            ExternalServiceError: Navidrome does not answer.
        """
        since = self._clock() - timedelta(days=days)
        page = await self._navidrome.get_album_list("recent", MAX_ALBUMS, 0)
        albums = [
            album["id"]
            for album in page.get("album") or []
            if (played := _moment(album.get("played"))) is not None and played >= since
        ]
        limiter = asyncio.Semaphore(_AT_ONCE)

        async def songs_of(album_id: str) -> list[PlayedSong]:
            async with limiter:
                album = await self._navidrome.get_album(album_id)
            found = (_played_song(song) for song in album.get("song") or [])
            return [song for song in found if song and song.played >= since]

        groups = await asyncio.gather(*(songs_of(album_id) for album_id in albums))
        songs = [song for group in groups for song in group]
        songs.sort(key=lambda song: (song.plays, song.played), reverse=True)
        return songs[:limit]


def _played_song(song: dict[str, Any]) -> PlayedSong | None:
    played = _moment(song.get("played"))
    if played is None or not song.get("artist") or not song.get("title"):
        return None
    return PlayedSong(
        artist=str(song["artist"]),
        title=str(song["title"]),
        album=song.get("album"),
        plays=int(song.get("playCount") or 0),
        played=played,
    )
