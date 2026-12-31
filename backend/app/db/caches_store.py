"""What was found and translated before: caches that may be emptied.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``. Every function that writes
commits.
"""

from __future__ import annotations

from sqlalchemy import and_, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CachedLyrics, CachedTranslation, _utc_now

LYRICS_NOTHING = "none"


async def get_cached_lyrics(
    session: AsyncSession, artist_key: str, title_key: str, album_key: str
) -> CachedLyrics | None:
    """What the lyrics search answered last for these folded names."""
    return await session.get(CachedLyrics, (artist_key, title_key, album_key))


async def save_cached_lyrics(session: AsyncSession, entry: CachedLyrics) -> None:
    """Remember an answer of the lyrics search in place of the previous one."""
    await session.merge(entry)
    await session.commit()


async def prune_cached_lyrics(
    session: AsyncSession, *, found_before: str, nothing_before: str
) -> int:
    """Delete the rows older than their kind may be; how many."""
    result = await session.execute(
        delete(CachedLyrics).where(
            or_(
                CachedLyrics.fetched_at < found_before,
                and_(
                    CachedLyrics.kind == LYRICS_NOTHING,
                    CachedLyrics.fetched_at < nothing_before,
                ),
            )
        )
    )
    await session.commit()
    return result.rowcount


async def clear_cached_lyrics(session: AsyncSession) -> int:
    """Forget every found lyrics; how many there were."""
    result = await session.execute(delete(CachedLyrics))
    await session.commit()
    return result.rowcount


async def get_cached_translation(session: AsyncSession, key: str) -> str | None:
    """The model's accepted answer to a request, by the request's hash."""
    row = await session.get(CachedTranslation, key)
    return None if row is None else row.answer


async def save_cached_translation(
    session: AsyncSession, key: str, *, model: str, answer: str
) -> None:
    """Remember an accepted answer."""
    await session.merge(
        CachedTranslation(key=key, model=model, answer=answer, created_at=_utc_now())
    )
    await session.commit()


async def clear_cached_translations(session: AsyncSession) -> int:
    """Forget every translation; how many there were."""
    result = await session.execute(delete(CachedTranslation))
    await session.commit()
    return result.rowcount
