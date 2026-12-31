"""A user's values of the settings a container declares.

They live in ``user_settings.extension_settings`` under the name of the
container, as one object. A value today's manifest does not accept counts as
not set and stays stored: a container that is rolled back finds it again.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.remote.protocol import (
    BooleanField,
    Manifest,
    NumberField,
    SelectField,
)
from app.user_settings.service import InvalidSettingError

AnyField = BooleanField | SelectField | NumberField


def accepts(field: AnyField, value: Any) -> bool:
    """Whether ``value`` is one the field can have."""
    if isinstance(field, BooleanField):
        return isinstance(value, bool)
    if isinstance(field, SelectField):
        return any(option.value == value for option in field.options)
    is_whole = isinstance(value, int) and not isinstance(value, bool)
    return is_whole and field.min <= value <= field.max


def resolved(manifest: Manifest, stored: Mapping[str, Any]) -> dict[str, Any]:
    """The value of every field: the user's, or the default."""
    return {
        field.key: stored[field.key]
        if accepts(field, stored.get(field.key))
        else field.default
        for field in manifest.settings
    }


class RemoteSettings:
    """Reads and changes the values of one user."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def values(self, telegram_user_id: int, manifest: Manifest) -> dict[str, Any]:
        """The settings in force for a container."""
        async with self._session_factory() as session:
            stored = await _stored(session, telegram_user_id, manifest.name)
        return resolved(manifest, stored)

    async def update(
        self, telegram_user_id: int, manifest: Manifest, changes: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Store ``changes`` (``None`` = back to the default) and resolve.

        Raises:
            InvalidSettingError: no such field, or not a value of it.
        """
        fields = {field.key: field for field in manifest.settings}
        for key, value in changes.items():
            if key not in fields:
                raise InvalidSettingError(f"{key!r} is not a setting")
            if value is not None and not accepts(fields[key], value):
                raise InvalidSettingError(f"{key}: {value!r} is not allowed")
        async with self._session_factory() as session:
            stored = await _stored(session, telegram_user_id, manifest.name)
            stored.update(changes)
            stored = {key: value for key, value in stored.items() if value is not None}
            await repository.update_user_settings(
                session, telegram_user_id, {}, {manifest.name: stored or None}
            )
        return resolved(manifest, stored)


async def _stored(
    session: AsyncSession, telegram_user_id: int, name: str
) -> dict[str, Any]:
    row = await repository.get_user_settings(session, telegram_user_id)
    values = ((row.extension_settings if row else None) or {}).get(name)
    return dict(values) if isinstance(values, dict) else {}
