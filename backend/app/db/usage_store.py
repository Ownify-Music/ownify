"""What people use: their requests, and rows of ``llm_usage``.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LlmUsage, Request


async def count_requests_of(
    session: AsyncSession,
    user_ids: Sequence[int],
    *,
    since: str,
    active_statuses: Sequence[str],
) -> dict[int, tuple[int, int]]:
    """Per person: requests made since then, and those worked on now.

    The parts of a playlist count as one request, and what a scan of the
    library registers does not count.
    """
    made = Request.created_at >= since
    active = Request.status.in_(active_statuses)
    rows = await session.execute(
        select(
            Request.telegram_user_id,
            func.sum(case((made, 1), else_=0)),
            func.sum(case((active, 1), else_=0)),
        )
        .where(
            Request.telegram_user_id.in_(user_ids),
            Request.parent_request_id.is_(None),
            Request.source_type != "library",
            or_(made, active),
        )
        .group_by(Request.telegram_user_id)
    )
    return {user_id: (int(day), int(now)) for user_id, day, now in rows}


async def list_llm_usage(session: AsyncSession, day: str) -> dict[int, int]:
    """Tokens by person on ``day``."""
    rows = await session.execute(
        select(LlmUsage.telegram_user_id, LlmUsage.tokens).where(LlmUsage.day == day)
    )
    return {user_id: tokens for user_id, tokens in rows}


async def add_llm_usage(
    session: AsyncSession, day: str, telegram_user_id: int, calls: int, tokens: int
) -> None:
    """Add to a person's use of ``day`` and commit."""
    result = await session.execute(
        update(LlmUsage)
        .where(LlmUsage.day == day, LlmUsage.telegram_user_id == telegram_user_id)
        .values(calls=LlmUsage.calls + calls, tokens=LlmUsage.tokens + tokens)
    )
    if not result.rowcount:  # type: ignore[attr-defined]
        session.add(
            LlmUsage(
                day=day,
                telegram_user_id=telegram_user_id,
                calls=calls,
                tokens=tokens,
            )
        )
    await session.commit()
