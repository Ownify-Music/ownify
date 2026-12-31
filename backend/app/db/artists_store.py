"""Artists as open databases describe them: a cache that may be deleted.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``. Every function that writes
commits.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Artist,
    ArtistBiography,
    ArtistName,
    ArtistRelease,
    SimilarTracks,
)


async def get_artist(session: AsyncSession, mbid: str) -> Artist | None:
    """The stored artist of a MusicBrainz id."""
    return await session.get(Artist, mbid)


async def save_artist(session: AsyncSession, mbid: str, **fields: Any) -> Artist:
    """Insert the artist or set ``fields`` on the stored one."""
    artist = await session.get(Artist, mbid)
    if artist is None:
        artist = Artist(mbid=mbid, name="")
        session.add(artist)
    for key, value in fields.items():
        setattr(artist, key, value)
    await session.commit()
    return artist


async def get_artist_name(session: AsyncSession, key: str) -> ArtistName | None:
    """What is known about a folded artist name."""
    return await session.get(ArtistName, key)


async def save_artist_name(
    session: AsyncSession, key: str, *, name: str, mbid: str | None, checked_at: str
) -> None:
    """Remember which artist a name is; ``mbid=None`` = nobody certain."""
    await session.merge(
        ArtistName(name_key=key, name=name, mbid=mbid, checked_at=checked_at)
    )
    await session.commit()


async def forget_unknown_artist(session: AsyncSession, key: str) -> None:
    """Let an unknown name be looked up again."""
    await session.execute(
        delete(ArtistName).where(ArtistName.name_key == key, ArtistName.mbid.is_(None))
    )
    await session.commit()


async def list_artist_biographies(
    session: AsyncSession, mbid: str
) -> list[ArtistBiography]:
    """The biographies read so far, one per language."""
    rows = await session.execute(
        select(ArtistBiography).where(ArtistBiography.mbid == mbid)
    )
    return list(rows.scalars().all())


async def save_artist_biography(
    session: AsyncSession,
    mbid: str,
    language: str,
    *,
    text: str | None,
    url: str | None,
    fetched_at: str,
) -> None:
    """Store a biography; ``text=None`` = no article in that language."""
    await session.merge(
        ArtistBiography(
            mbid=mbid, language=language, text=text, url=url, fetched_at=fetched_at
        )
    )
    await session.commit()


async def list_artist_releases(session: AsyncSession, mbid: str) -> list[ArtistRelease]:
    """The stored releases of an artist, oldest first."""
    rows = await session.execute(
        select(ArtistRelease)
        .where(ArtistRelease.mbid == mbid)
        .order_by(
            ArtistRelease.first_release_date.is_(None),
            ArtistRelease.first_release_date,
            ArtistRelease.title,
        )
    )
    return list(rows.scalars().all())


async def save_artist_releases(
    session: AsyncSession,
    mbid: str,
    releases: Sequence[tuple[str, str, str, str | None]],
    *,
    read_at: str,
) -> None:
    """Replace an artist's releases: ``(release group, title, type, date)``."""
    await session.execute(delete(ArtistRelease).where(ArtistRelease.mbid == mbid))
    session.add_all(
        ArtistRelease(
            mbid=mbid,
            release_group=group,
            title=title,
            type=kind,
            first_release_date=date,
        )
        for group, title, kind, date in {r[0]: r for r in releases}.values()
    )
    artist = await session.get(Artist, mbid)
    if artist is not None:
        artist.releases_at = read_at
    await session.commit()


async def get_similar_tracks(session: AsyncSession, key: str) -> SimilarTracks | None:
    """The stored neighbours of a track."""
    return await session.get(SimilarTracks, key)


async def save_similar_tracks(
    session: AsyncSession, key: str, items: Sequence[dict[str, Any]], *, fetched_at: str
) -> None:
    """Store the neighbours of a track; none at all is an answer too."""
    await session.merge(
        SimilarTracks(track_key=key, items=list(items), fetched_at=fetched_at)
    )
    await session.commit()
