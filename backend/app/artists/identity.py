"""Which MusicBrainz artist an artist of the library is.

Names repeat: MusicBrainz knows several artists called «Кино». A wrong
biography is worse than none, so a name alone is never enough when there is
something to compare: the artist must have released an album the library
has. The answer, «unknown» included, is stored in ``artist_names``.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.artists.releases import ArtistReleases, ReleaseGroup
from app.core.musicbrainz_client import MusicBrainzClient
from app.db import repository
from app.library.editions import same_release
from app.library.names import fold, names_match

logger = logging.getLogger(__name__)

UNKNOWN_TTL = timedelta(days=7)
VARIOUS_ARTISTS = "89ad4ac3-39f7-470e-963a-56509c546377"
# as many homonyms are compared by their releases, one request each
MAX_CANDIDATES = 5
# albums two artists of one name hardly share by chance
_ENOUGH_ALBUMS = 2
_NOT_ARTISTS = frozenset(
    {"various artists", "various", "va", "v a", "разные исполнители", "unknown artist"}
)
_MBID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


@dataclass(frozen=True)
class _Match:
    artist: Mapping[str, Any]
    albums: int
    releases: list[ReleaseGroup]


def is_mbid(value: str | None) -> bool:
    return bool(value and _MBID.fullmatch(value.lower()))


def is_real_artist(name: str) -> bool:
    """``Various Artists`` and the like are not looked up."""
    return bool(fold(name)) and fold(name) not in _NOT_ARTISTS


def artist_names(artist: Mapping[str, Any]) -> list[str]:
    """The name, the sort name and the aliases of a MusicBrainz artist."""
    raw = [artist.get("name"), artist.get("sort-name")]
    raw += [a.get("name") for a in artist.get("aliases") or [] if isinstance(a, dict)]
    return [str(name) for name in raw if name]


class ArtistIdentifier:
    """Finds and remembers the MusicBrainz id of an artist name."""

    def __init__(
        self,
        client: MusicBrainzClient,
        releases: ArtistReleases,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._client = client
        self._releases = releases
        self._session_factory = session_factory
        self._clock = clock

    async def known(self, name: str) -> tuple[bool, str | None]:
        """What is stored for a name: ``(answered, mbid)``."""
        if not is_real_artist(name):
            return True, None
        async with self._session_factory() as session:
            row = await repository.get_artist_name(session, fold(name))
        if row is None:
            return False, None
        if row.mbid is None and self._expired(row.checked_at):
            return False, None
        return True, row.mbid

    async def identify(
        self,
        name: str,
        albums: Sequence[str] = (),
        *,
        tagged_id: str | None = None,
        background: bool = False,
    ) -> str | None:
        """The artist's MusicBrainz id, ``None`` when there is no safe answer.

        ``albums`` are the titles the library has; ``tagged_id`` is an id the
        files themselves carry.

        Raises:
            ExternalServiceError: MusicBrainz did not answer (nothing is
                stored, so the next call asks again).
        """
        answered, mbid = await self.known(name)
        if answered:
            return mbid
        if is_mbid(tagged_id) and tagged_id != VARIOUS_ARTISTS:
            artist = await self._client.get(
                f"/artist/{tagged_id}", {}, background=background
            )
            if artist.get("id"):
                await self._remember(name, artist, None)
                return str(artist["id"])
        match = await self._search(name, albums, background=background)
        await self._remember(
            name, match.artist if match else None, match.releases if match else None
        )
        logger.info(
            "artist %r is %s", name, match.artist.get("id") if match else "unknown"
        )
        return str(match.artist["id"]) if match else None

    async def _search(
        self, name: str, albums: Sequence[str], *, background: bool
    ) -> _Match | None:
        found = await self._client.search_artists(name, 25, background=background)
        candidates = [
            artist
            for artist in found
            if artist.get("id")
            and artist["id"] != VARIOUS_ARTISTS
            and any(names_match(name, known) for known in artist_names(artist))
        ]
        if not albums:
            only = candidates[0] if len(candidates) == 1 else None
            return _Match(only, 0, []) if only and _is_top(only) else None
        best: list[_Match] = []
        for artist in candidates[:MAX_CANDIDATES]:
            groups = await self._releases.fetch(artist["id"], background=background)
            shared = sum(
                any(same_release(album, group.title) for group in groups)
                for album in dict.fromkeys(albums)
            )
            if shared >= _ENOUGH_ALBUMS:
                return _Match(artist, shared, groups)
            if shared:
                best.append(_Match(artist, shared, groups))
        return best[0] if len(best) == 1 else None

    async def _remember(
        self,
        name: str,
        artist: Mapping[str, Any] | None,
        releases: list[ReleaseGroup] | None,
    ) -> None:
        now = self._clock().isoformat()
        async with self._session_factory() as session:
            if artist is not None:
                await repository.save_artist(
                    session,
                    str(artist["id"]),
                    name=str(artist.get("name") or name),
                    disambiguation=artist.get("disambiguation") or None,
                    country=artist.get("country") or None,
                )
            await repository.save_artist_name(
                session,
                fold(name),
                name=name,
                mbid=str(artist["id"]) if artist is not None else None,
                checked_at=now,
            )
        if artist is not None and releases:
            await self._releases.store(str(artist["id"]), releases)

    def _expired(self, checked_at: str) -> bool:
        when = datetime.fromisoformat(checked_at)
        when = when if when.tzinfo else when.replace(tzinfo=UTC)
        return self._clock() - when > UNKNOWN_TTL


def _is_top(artist: Mapping[str, Any]) -> bool:
    return int(artist.get("score") or 0) >= 90
