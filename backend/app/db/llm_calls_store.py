"""Rows of ``llm_calls``: what the language model did and what it cost.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``.
"""

from __future__ import annotations

from typing import Any, Literal

from sqlalchemy import delete, func, null, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LlmCall


async def add_llm_call(session: AsyncSession, call: LlmCall) -> None:
    session.add(call)
    await session.commit()


async def llm_cost_of(session: AsyncSession, day: str) -> float:
    """Dollars spent on ``day``."""
    spent = await session.scalar(
        select(func.sum(LlmCall.cost_usd)).where(LlmCall.day == day)
    )
    return float(spent or 0.0)


async def sum_llm_calls(
    session: AsyncSession,
    since: str,
    group: Literal["telegram_user_id", "extension", "model"] | None = None,
    *,
    telegram_user_id: int | None = None,
) -> list[tuple[Any, tuple[int, int, float | None]]]:
    """``(key, (calls, tokens, cost))`` since a day, the most tokens first.

    Without ``group`` there is one row, and none when nothing was called.
    """
    key = getattr(LlmCall, group) if group else null()
    tokens = func.sum(LlmCall.prompt_tokens + LlmCall.completion_tokens)
    query = (
        select(key, func.count(), tokens, func.sum(LlmCall.cost_usd))
        .where(LlmCall.day >= since)
        .having(func.count() > 0)
        .order_by(tokens.desc())
    )
    if telegram_user_id is not None:
        query = query.where(LlmCall.telegram_user_id == telegram_user_id)
    if group:
        query = query.group_by(key)
    return [
        (name, (int(calls), int(used), None if cost is None else float(cost)))
        for name, calls, used, cost in await session.execute(query)
    ]


async def sum_llm_calls_of_tracks(
    session: AsyncSession, since: str, model: str
) -> tuple[int, int, int, int]:
    """Translated tracks, calls, tokens in and tokens out since a day.

    A track counts once for each day it was translated on.
    """
    each = (
        select(
            func.count().label("calls"),
            func.sum(LlmCall.prompt_tokens).label("prompt"),
            func.sum(LlmCall.completion_tokens).label("completion"),
        )
        .where(
            LlmCall.day >= since,
            LlmCall.model == model,
            LlmCall.track_id.is_not(None),
        )
        .group_by(LlmCall.track_id, LlmCall.day)
        .subquery()
    )
    row = await session.execute(
        select(
            func.count(),
            func.sum(each.c.calls),
            func.sum(each.c.prompt),
            func.sum(each.c.completion),
        ).select_from(each)
    )
    tracks, calls, prompt, completion = (int(value or 0) for value in row.one())
    return tracks, calls, prompt, completion


async def prune_llm_calls(session: AsyncSession, before: str) -> None:
    """Forget the calls made before a day."""
    await session.execute(delete(LlmCall).where(LlmCall.day < before))
    await session.commit()
