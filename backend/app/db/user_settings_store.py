"""Rows of ``user_settings``: read one, write a few columns of it.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import UserSettings, _utc_now
from app.db.upsert import insert_for

MAX_RECENT_LANGUAGES = 5


async def get_user_settings(
    session: AsyncSession, telegram_user_id: int
) -> UserSettings | None:
    """The user's settings row, or ``None`` when they never changed one."""
    return await session.get(UserSettings, telegram_user_id)


async def update_user_settings(
    session: AsyncSession,
    telegram_user_id: int,
    values: Mapping[str, Any],
    extension_values: Mapping[str, Any] | None = None,
    recent_language: str | None = None,
) -> UserSettings:
    """Write the given columns (``None`` = back to the default) and commit.

    ``extension_values`` change keys of the JSON column
    ``extension_settings`` the same way (``None`` removes the key).
    ``recent_language`` moves to the front of the user's lyrics languages. The
    row is created on the first change.
    """
    row = await session.get(UserSettings, telegram_user_id)
    if row is None:
        row = UserSettings(telegram_user_id=telegram_user_id)
        session.add(row)
    for column, value in values.items():
        setattr(row, column, value)
    if extension_values:
        merged = dict(row.extension_settings or {})
        for key, value in extension_values.items():
            if value is None:
                merged.pop(key, None)
            else:
                merged[key] = value
        # a new object, so the ORM sees the JSON column change
        row.extension_settings = merged or None
    if recent_language:
        others = [
            code for code in row.recent_languages or [] if code != recent_language
        ]
        row.recent_languages = [recent_language, *others][:MAX_RECENT_LANGUAGES]
    row.updated_at = _utc_now()
    await session.commit()
    return row


async def set_telegram_language(
    session: AsyncSession, telegram_user_id: int, language_code: str
) -> None:
    """Record the language code a client reported and commit.

    One statement, because the bot and the Mini App may report a new user at
    the same moment.
    """
    statement = insert_for(session, UserSettings).values(
        telegram_user_id=telegram_user_id, telegram_language=language_code
    )
    await session.execute(
        statement.on_conflict_do_update(
            index_elements=[UserSettings.telegram_user_id],
            set_={"telegram_language": language_code},
        )
    )
    await session.commit()
