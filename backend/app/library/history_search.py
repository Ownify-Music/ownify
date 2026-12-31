"""Search in a user's request history.

Every word of the query must occur in the request's artist, album, track or
typed query, whatever script either side is written in: ``мещера`` finds
``Meschera`` and ``meshchera`` finds both. SQLite cannot fold spellings, so
the user's rows are read as light tuples, matched in memory, and only the
page asked for is loaded in full.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from functools import lru_cache
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import ColumnElement

from app.db.models import Request
from app.db.statuses import TERMINAL_STATES
from app.library.names import fold, to_cyrillic, variants

HistoryStatus = Literal[
    "active", "completed", "completed_partial", "failed", "cancelled"
]

# a shorter query matches nearly everything
MIN_QUERY_LENGTH = 2


async def find_history(
    session: AsyncSession,
    telegram_user_id: int,
    *,
    query: str | None = None,
    status: HistoryStatus | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Request], int]:
    """One page of the user's requests, newest first, and how many match.

    ``status`` narrows to one terminal status, or to the requests still
    under way (``active``).
    """
    filters = [Request.telegram_user_id == telegram_user_id, *_status_filter(status)]
    words = query_words(query)
    if words:
        ids = await _matching_ids(session, filters, words)
        return await _load(session, ids[offset : offset + limit]), len(ids)
    total = await session.scalar(
        select(func.count()).select_from(Request).where(*filters)
    )
    rows = await session.scalars(
        select(Request)
        .where(*filters)
        .order_by(Request.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(rows), int(total or 0)


def _status_filter(status: HistoryStatus | None) -> list[ColumnElement[bool]]:
    if status is None:
        return []
    if status == "active":
        return [Request.status.not_in(sorted(TERMINAL_STATES))]
    return [Request.status == status]


def query_words(query: str | None) -> list[tuple[str, ...]]:
    """The spellings of each word of the query; empty when it is too short."""
    folded = fold(query)
    if len(folded) < MIN_QUERY_LENGTH:
        return []
    return [variants(word) for word in folded.split()]


@lru_cache(maxsize=20_000)
def _haystack(texts: tuple[str | None, ...]) -> str:
    """The folded texts of a request, followed by their Cyrillic reading."""
    folded = fold(" ".join(text for text in texts if text))
    return f"{folded}\n{to_cyrillic(folded)}"


def matches(texts: tuple[str | None, ...], words: Sequence[tuple[str, ...]]) -> bool:
    """Whether every word occurs in the texts in one of its spellings."""
    haystack = _haystack(texts)
    return all(any(form in haystack for form in forms) for forms in words)


async def _matching_ids(
    session: AsyncSession,
    filters: Sequence[ColumnElement[bool]],
    words: Sequence[tuple[str, ...]],
) -> list[str]:
    rows = (
        await session.execute(
            select(
                Request.id,
                Request.artist_name,
                Request.album_name,
                Request.track_title,
                Request.text_query,
            )
            .where(*filters)
            .order_by(Request.created_at.desc())
        )
    ).all()
    return await asyncio.to_thread(
        lambda: [row[0] for row in rows if matches(tuple(row[1:]), words)]
    )


async def _load(session: AsyncSession, ids: Sequence[str]) -> list[Request]:
    """The requests ``ids`` in that order."""
    if not ids:
        return []
    rows = await session.scalars(select(Request).where(Request.id.in_(ids)))
    by_id = {row.id: row for row in rows}
    return [by_id[request_id] for request_id in ids if request_id in by_id]
