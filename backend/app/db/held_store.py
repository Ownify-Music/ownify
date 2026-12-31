"""Rows of ``held_notifications``: messages that wait for the morning.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import HeldNotification, _utc_now
from app.db.upsert import insert_for


async def hold_notification(
    session: AsyncSession,
    telegram_user_id: int,
    request_id: str,
    notification_type: str,
    payload: Mapping[str, Any],
) -> None:
    """Keep a message; it takes the place of the request's earlier one."""
    values = {
        "type": notification_type,
        "payload": dict(payload),
        "held_at": _utc_now(),
    }
    await session.execute(
        insert_for(session, HeldNotification)
        .values(telegram_user_id=telegram_user_id, request_id=request_id, **values)
        .on_conflict_do_update(
            index_elements=[
                HeldNotification.telegram_user_id,
                HeldNotification.request_id,
            ],
            set_=values,
        )
    )
    await session.commit()


async def list_held_notifications(
    session: AsyncSession, telegram_user_id: int
) -> Sequence[HeldNotification]:
    """What waits for a person, the oldest first."""
    rows = await session.scalars(
        select(HeldNotification)
        .where(HeldNotification.telegram_user_id == telegram_user_id)
        .order_by(HeldNotification.held_at, HeldNotification.request_id)
    )
    return rows.all()


async def list_people_with_held_notifications(session: AsyncSession) -> Sequence[int]:
    rows = await session.scalars(select(HeldNotification.telegram_user_id).distinct())
    return rows.all()


async def forget_held_notifications(
    session: AsyncSession, held: Sequence[HeldNotification]
) -> None:
    """Delete these messages, but not one that took the place of one of them."""
    for row in held:
        await session.execute(
            delete(HeldNotification).where(
                HeldNotification.telegram_user_id == row.telegram_user_id,
                HeldNotification.request_id == row.request_id,
                HeldNotification.held_at == row.held_at,
            )
        )
    await session.commit()


async def forget_held_notification(
    session: AsyncSession, telegram_user_id: int, request_id: str
) -> None:
    """Delete the request's message: a newer one was sent."""
    await session.execute(
        delete(HeldNotification).where(
            HeldNotification.telegram_user_id == telegram_user_id,
            HeldNotification.request_id == request_id,
        )
    )
    await session.commit()
