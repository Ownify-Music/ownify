"""Request rows as a test looks at them."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Request


async def requests_of(session: AsyncSession, telegram_user_id: int) -> list[Request]:
    """A user's requests, the newest first."""
    found = await session.scalars(
        select(Request)
        .where(Request.telegram_user_id == telegram_user_id)
        .order_by(Request.created_at.desc())
    )
    return list(found)
