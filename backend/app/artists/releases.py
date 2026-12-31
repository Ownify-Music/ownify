"""What an artist released, from MusicBrainz.

A *release group* is an album as people think of it; its *releases* are the
editions. Only official ones are read. The list of an artist is kept for
:data:`TTL`; a stale list is still used while MusicBrainz does not answer.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import ExternalServiceError
from app.core.musicbrainz_client import MusicBrainzClient, quote
from app.db import repository
from app.library.names import names_match

logger = logging.getLogger(__name__)

TTL = timedelta(days=7)
_PAGE = 100
_MAX_PAGES = 5
# a secondary type says more than the primary one; the first match counts
_SECONDARY = (
    ("Live", "live"),
    ("Compilation", "compilation"),
    ("Demo", "demo"),
    ("Soundtrack", "soundtrack"),
    ("Remix", "remix"),
    ("DJ-mix", "remix"),
)
_PRIMARY = {"Album": "album", "EP": "ep", "Single": "single"}
# media that hold no music files of the album
_OTHER_MEDIA = ("dvd", "blu-ray", "vhs", "video", "laserdisc")


@dataclass(frozen=True)
class ReleaseGroup:
    """An album, EP or single of an artist."""

    id: str
    title: str
    type: str
    date: str | None = None

    @property
    def year(self) -> int | None:
        return year_of(self.date)


@dataclass(frozen=True)
class Edition:
    """One edition of a release group."""

    release_id: str
    title: str
    tracks: int
    date: str | None = None
    note: str | None = None

    @property
    def year(self) -> int | None:
        return year_of(self.date)


def year_of(date: str | None) -> int | None:
    """The year of ``2019``, ``2019-03`` or ``2019-03-01``."""
    head = (date or "")[:4]
    return int(head) if head.isdigit() else None


def release_type(primary: Any, secondary: Any) -> str:
    """The one word a release is filed under."""
    names = set(secondary or ())
    for name, kind in _SECONDARY:
        if name in names:
            return kind
    return _PRIMARY.get(str(primary), "album")


def parse_group(source: Mapping[str, Any]) -> ReleaseGroup:
    return ReleaseGroup(
        id=str(source["id"]),
        title=str(source.get("title") or ""),
        type=release_type(source.get("primary-type"), source.get("secondary-types")),
        date=str(source.get("first-release-date") or "") or None,
    )


def group_editions(releases: list[Mapping[str, Any]]) -> list[Edition]:
    """The distinct editions: one per title and number of tracks, oldest first."""
    found: dict[tuple[str, int], Edition] = {}
    for release in releases:
        edition = _edition(release)
        if edition is None:
            continue
        key = (edition.title.casefold(), edition.tracks)
        known = found.get(key)
        if known is None or _by_date(edition) < _by_date(known):
            found[key] = edition
    return sorted(found.values(), key=lambda e: (_by_date(e), e.tracks))


def _by_date(edition: Edition) -> str:
    return edition.date or "9999"


def _edition(release: Mapping[str, Any]) -> Edition | None:
    if release.get("status") not in (None, "Official"):
        return None
    tracks = sum(
        int(medium.get("track-count") or 0)
        for medium in release.get("media") or []
        if not str(medium.get("format") or "").lower().startswith(_OTHER_MEDIA)
        and not str(medium.get("format") or "").lower().endswith("video")
    )
    if not tracks:
        return None
    return Edition(
        release_id=str(release["id"]),
        title=str(release.get("title") or ""),
        tracks=tracks,
        date=str(release.get("date") or "") or None,
        note=str(release.get("disambiguation") or "") or None,
    )


class ArtistReleases:
    """Release groups of identified artists, cached in ``artist_releases``."""

    def __init__(
        self,
        client: MusicBrainzClient,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._client = client
        self._session_factory = session_factory
        self._clock = clock

    async def of_artist(
        self, mbid: str, *, background: bool = False
    ) -> list[ReleaseGroup]:
        """Every release of the artist, oldest first.

        Raises:
            ExternalServiceError: nothing is stored and MusicBrainz is down.
        """
        async with self._session_factory() as session:
            artist = await repository.get_artist(session, mbid)
            rows = await repository.list_artist_releases(session, mbid)
        read_at = artist.releases_at if artist is not None else None
        stored = [
            ReleaseGroup(r.release_group, r.title, r.type, r.first_release_date)
            for r in rows
        ]
        if read_at is not None and self._clock() - stored_time(read_at) < TTL:
            return stored
        try:
            groups = await self.fetch(mbid, background=background)
        except ExternalServiceError as error:
            if read_at is None:
                raise
            logger.info("releases of %s stay as they were: %s", mbid, error)
            return stored
        await self.store(mbid, groups)
        return groups

    async def fetch(self, mbid: str, *, background: bool = False) -> list[ReleaseGroup]:
        """Read the list from MusicBrainz without storing it."""
        found: list[ReleaseGroup] = []
        for page in range(_MAX_PAGES):
            body = await self._client.get(
                "/release-group",
                {
                    "artist": mbid,
                    "release-group-status": "website-default",
                    "type": "album|ep|single",
                    "limit": _PAGE,
                    "offset": page * _PAGE,
                },
                background=background,
            )
            groups = body.get("release-groups") or []
            found += [parse_group(g) for g in groups if g.get("id")]
            if not groups or len(found) >= int(body.get("release-group-count") or 0):
                break
        return sorted(found, key=lambda g: (g.date or "9999", g.title))

    async def store(self, mbid: str, groups: list[ReleaseGroup]) -> None:
        async with self._session_factory() as session:
            await repository.save_artist_releases(
                session,
                mbid,
                [(g.id, g.title, g.type, g.date) for g in groups],
                read_at=self._clock().isoformat(),
            )

    async def group_of(self, mbid: str, title: str) -> str | None:
        """The id of the release group an edition called ``title`` belongs to."""
        body = await self._client.get(
            "/release",
            {
                "query": f"arid:{mbid} AND release:{quote(title)} AND status:official",
                "limit": 25,
            },
        )
        for release in body.get("releases") or []:
            group = release.get("release-group") or {}
            if group.get("id") and names_match(title, release.get("title")):
                return str(group["id"])
        return None

    async def editions(
        self, release_group: str, *, background: bool = False
    ) -> list[Edition]:
        """The official editions of a release group (never cached)."""
        body = await self._client.get(
            "/release",
            {"release-group": release_group, "inc": "media", "limit": _PAGE},
            background=background,
        )
        return group_editions(body.get("releases") or [])


def stored_time(stored: str) -> datetime:
    """When a row was written; without a zone it is UTC."""
    when = datetime.fromisoformat(stored)
    return when if when.tzinfo else when.replace(tzinfo=UTC)
