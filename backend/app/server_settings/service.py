"""Settings an administrator changes lie over the values of ``.env``.

A changed value is kept in the database and written into the settings object
everybody reads, at the start and with every change. The value ``.env`` had is
remembered, so taking a change back needs no restart.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.user_settings.service import InvalidSettingError

logger = logging.getLogger(__name__)

# the key of the changed values in ``server_state``
STATE_KEY = "server_settings"


@dataclass(frozen=True)
class SettingsGroup:
    """Settings that share a settings object.

    The fields of ``model`` (each optional, ``None`` = the value of ``.env``)
    validate them; ``target()`` is the object with fields of the same names.
    ``changed()`` runs after one of them changed, for whoever keeps a copy.
    """

    model: type[BaseModel]
    target: Callable[[], Any]
    changed: Callable[[], Awaitable[None]] | None = None

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(self.model.model_fields)

    def parse(self, key: str, value: Any) -> Any:
        """``value`` as the model accepts it; :class:`InvalidSettingError`."""
        try:
            return getattr(self.model.model_validate({key: value}), key)
        except ValidationError as error:
            message = error.errors()[0].get("msg", "invalid value")
            raise InvalidSettingError(f"{key}: {message}") from error


@dataclass(frozen=True)
class ServerValues:
    """The values in force, those of ``.env``, and which were changed."""

    values: dict[str, Any]
    defaults: dict[str, Any]
    customized: tuple[str, ...]


class ServerSettings:
    """Reads and changes the settings of the server."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        groups: Sequence[SettingsGroup],
    ) -> None:
        self._session_factory = session_factory
        self._group_of = {key: group for group in groups for key in group.keys}
        self._defaults = {key: self._read(key) for key in self._group_of}
        self._changed: dict[str, Any] = {}
        self._lock = asyncio.Lock()
        self.on_changed: Callable[[], None] | None = None

    async def load(self) -> None:
        """Apply the stored changes; one that is no longer valid is ignored."""
        async with self._session_factory() as session:
            stored = await repository.get_server_state(session, STATE_KEY) or {}
        for key, value in stored.items():
            group = self._group_of.get(key)
            if group is None:
                continue  # of a module that is switched off
            try:
                self._apply(key, group.parse(key, value))
            except InvalidSettingError as error:
                logger.warning("a changed setting of the server is ignored: %s", error)

    def view(self) -> ServerValues:
        values = {key: self._shown(key, self._read(key)) for key in self._group_of}
        defaults = {key: self._shown(key, raw) for key, raw in self._defaults.items()}
        return ServerValues(values, defaults, tuple(self._changed))

    async def update(self, changes: Mapping[str, Any]) -> ServerValues:
        """Store and apply ``changes`` (``None`` = back to ``.env``).

        Raises:
            InvalidSettingError: a key is no setting of the server, or its
                value is refused; then nothing is changed.
        """
        parsed: dict[str, Any] = {}
        for key, value in changes.items():
            if key not in self._group_of:
                raise InvalidSettingError(f"{key!r} is not a setting of the server")
            parsed[key] = (
                None if value is None else self._group_of[key].parse(key, value)
            )
        async with self._lock:
            await self._store(parsed)
            for key, value in parsed.items():
                self._apply(key, value)
        logger.info("settings of the server changed: %s", ", ".join(parsed))
        # a group is told once, whatever number of its settings changed
        for group in {id(g): g for g in map(self._group_of.get, parsed) if g}.values():
            if group.changed is not None:
                await group.changed()
        if self.on_changed is not None:
            self.on_changed()
        return self.view()

    async def _store(self, changes: Mapping[str, Any]) -> None:
        async with self._session_factory() as session:
            stored = await repository.get_server_state(session, STATE_KEY) or {}
            merged = {**stored, **changes}
            kept = {key: value for key, value in merged.items() if value is not None}
            await repository.set_server_state(session, STATE_KEY, kept)

    def _apply(self, key: str, value: Any) -> None:
        if value is None:
            self._changed.pop(key, None)
        else:
            self._changed[key] = value
        in_force = self._defaults[key] if value is None else value
        setattr(self._group_of[key].target(), key, in_force)

    def _read(self, key: str) -> Any:
        return getattr(self._group_of[key].target(), key)

    def _shown(self, key: str, value: Any) -> Any:
        """One spelling for a value of ``.env`` and a chosen one."""
        try:
            return self._group_of[key].parse(key, value)
        except InvalidSettingError:
            return value
