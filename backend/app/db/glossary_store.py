"""The glossary's terms, and the lyrics files of an artist's songs.

Part of the repository (:mod:`app.db.repository`); callers pass in an
``AsyncSession``.
"""

from __future__ import annotations

from collections.abc import Collection
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.lyrics_statuses import TRANSLATED_STATUSES
from app.db.models import CachedLyrics, GlossaryTerm, Request, Track

_ARTIST = func.coalesce(Track.artist_name, Request.artist_name)


class GlossaryArtist(NamedTuple):
    """An artist with terms."""

    key: str
    name: str
    terms: int


class TranslatedFile(NamedTuple):
    """The lyrics file of a translated song."""

    title: str | None
    path: str


async def list_glossary_artists(session: AsyncSession) -> list[GlossaryArtist]:
    """Every artist with terms, by name; the count is over all languages."""
    stmt = (
        select(
            GlossaryTerm.artist_key, func.max(GlossaryTerm.artist_name), func.count()
        )
        .group_by(GlossaryTerm.artist_key)
        .order_by(GlossaryTerm.artist_key)
    )
    return [GlossaryArtist(*row) for row in await session.execute(stmt)]


async def list_glossary_terms(
    session: AsyncSession, artist_keys: Collection[str], language: str
) -> list[GlossaryTerm]:
    """The terms of these artists for one language, by their original."""
    stmt = (
        select(GlossaryTerm)
        .where(
            GlossaryTerm.artist_key.in_(list(artist_keys)),
            GlossaryTerm.language == language,
        )
        .order_by(GlossaryTerm.original_key, GlossaryTerm.id)
    )
    return list((await session.execute(stmt)).scalars())


async def delete_glossary_term(session: AsyncSession, term_id: int) -> bool:
    """Delete a term; whether there was one."""
    term = await session.get(GlossaryTerm, term_id)
    if term is None:
        return False
    await session.delete(term)
    await session.commit()
    return True


async def list_artist_spellings(session: AsyncSession) -> set[str]:
    """Every artist name on a track with lyrics, as it is written there."""
    stmt = (
        select(_ARTIST)
        .join(Request, Request.id == Track.request_id)
        .where(Track.lyrics_file_path.is_not(None))
        .distinct()
    )
    return {name for name in (await session.execute(stmt)).scalars() if name}


async def list_translated_files(
    session: AsyncSession, artists: Collection[str], language: str, *, limit: int
) -> list[TranslatedFile]:
    """The files of the artists' songs translated to the language; newest first."""
    stmt = (
        select(func.max(Track.title), Track.lyrics_file_path)
        .join(Request, Request.id == Track.request_id)
        .where(
            _ARTIST.in_(list(artists)),
            Track.lyrics_file_path.is_not(None),
            Track.lyrics_status.in_(TRANSLATED_STATUSES),
            Track.translated_as.startswith(f"{language}:", autoescape=True),
        )
        .group_by(Track.lyrics_file_path)
        .order_by(func.max(Track.id).desc())
        .limit(limit)
    )
    return [TranslatedFile(*row) for row in await session.execute(stmt)]


async def list_found_lyrics(
    session: AsyncSession, artist_keys: Collection[str]
) -> dict[str, str]:
    """The original lyrics of the artists' songs that are remembered, by title."""
    stmt = select(CachedLyrics.title_key, CachedLyrics.text).where(
        CachedLyrics.artist_key.in_(list(artist_keys)), CachedLyrics.text.is_not(None)
    )
    return {title: text for title, text in await session.execute(stmt) if text}
