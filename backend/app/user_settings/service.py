"""Effective per-user settings and their updates.

``effective value = master switch (.env) → the user's value → .env default``.
A user's stored ``NULL`` means "the default", so a changed ``.env`` default
reaches everybody who never chose a value.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.db import repository
from app.lyrics.language import normalize_language_code
from app.user_settings.catalog import (
    INTERFACE_LANGUAGE,
    SETTING_KEYS,
    TARGET_LANGUAGE,
    THEME,
    THEME_TELEGRAM,
    TRANSLATION,
    TRANSLATION_OFF,
    WEEKLY_ALBUM,
    locked_settings,
    server_defaults,
)
from app.user_settings.locale import (
    chosen_locale,
    default_locale,
    followed_locale,
    match_locale,
    resolve_locale,
)

logger = logging.getLogger(__name__)

_LANGUAGE_CODE = re.compile(r"[a-z]{2}")


class SettingLockedError(Exception):
    """A user tried to change a setting the server locks for everybody."""

    def __init__(self, key: str, code: str) -> None:
        super().__init__(f"The setting {key!r} is locked on this server: {code}")
        self.key = key
        self.code = code


@dataclass(frozen=True)
class EffectiveSettings:
    """What a user's settings are, and why.

    ``values`` are the settings in force; ``defaults`` the server defaults;
    ``customized`` the keys the user set themselves; ``locked`` the settings
    the server forbids changing, with the problem code; ``recent_languages`` the
    lyrics languages the user asked for, newest first.
    """

    values: dict[str, Any]
    defaults: dict[str, Any]
    customized: tuple[str, ...]
    locked: dict[str, str]
    recent_languages: tuple[str, ...] = ()


class InvalidSettingError(ValueError):
    """A change names no setting, or a value an extension's setting refuses."""


class UserSettingsService:
    """Read and change one user's settings: the core's and the extensions'.

    The core's settings are columns of ``user_settings``; the extensions'
    (``ExtensionRegistry.add_user_settings``) live in its JSON column
    ``extension_settings`` and are validated by their model.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
        extension_settings: Sequence[Any] = (),
    ) -> None:
        """Wire the service; ``ValueError`` for an unknown default language."""
        default_locale(settings)
        self._session_factory = session_factory
        self._settings = settings
        self._extensions = tuple(extension_settings)
        self._owner_of = {key: item for item in self._extensions for key in item.keys}
        self._keys = SETTING_KEYS + tuple(self._owner_of)
        self.on_changed: Callable[[int], None] | None = None

    @property
    def _default_locale(self) -> str:
        """Read each time: an administrator may change it."""
        return default_locale(self._settings)

    async def effective(self, telegram_user_id: int) -> EffectiveSettings:
        """The user's settings in force (one indexed read)."""
        async with self._session_factory() as session:
            row = await repository.get_user_settings(session, telegram_user_id)
        return self._resolve(row)

    async def update(
        self, telegram_user_id: int, changes: Mapping[str, Any]
    ) -> EffectiveSettings:
        """Store ``changes`` (``None`` = back to the default) and resolve.

        Raises:
            SettingLockedError: a changed key is locked by the server.
            InvalidSettingError: a key is not a setting, or an extension's
                setting refuses the value.
        """
        locked = locked_settings(self._settings)
        for key in changes:
            if key not in self._keys:
                raise InvalidSettingError(f"{key!r} is not a setting")
            if key in locked:
                raise SettingLockedError(key, locked[key])
        values = {key: value for key, value in changes.items() if key in SETTING_KEYS}
        if values.get(TARGET_LANGUAGE) is not None:
            values[TARGET_LANGUAGE] = normalize_language_code(values[TARGET_LANGUAGE])
        extension_values = self._validated(
            {key: value for key, value in changes.items() if key in self._owner_of}
        )
        async with self._session_factory() as session:
            row = await repository.update_user_settings(
                session,
                telegram_user_id,
                values,
                extension_values,
                recent_language=values.get(TARGET_LANGUAGE),
            )
        if self.on_changed is not None:
            self.on_changed(telegram_user_id)
        return self._resolve(row)

    async def locale_of(self, telegram_user_id: int) -> str:
        """The user's interface language; the default when it cannot be read."""
        try:
            async with self._session_factory() as session:
                row = await repository.get_user_settings(session, telegram_user_id)
            return resolve_locale(row, self._settings)
        except Exception:  # noqa: BLE001 - a language never stops a message
            logger.warning(
                "interface language of user %s unavailable; using %s",
                telegram_user_id,
                self._default_locale,
                exc_info=True,
            )
            return self._default_locale

    async def report_language(
        self, telegram_user_id: int, language_code: str | None
    ) -> str:
        """Record the language Telegram reports; return the user's locale.

        Nothing is written when it did not change, or when Telegram reports
        none (the last known one stays). A failing database gives the language
        that was reported.
        """
        code = (language_code or "").strip()
        try:
            async with self._session_factory() as session:
                row = await repository.get_user_settings(session, telegram_user_id)
                if not code or (row is not None and row.telegram_language == code):
                    return resolve_locale(row, self._settings)
                chosen = chosen_locale(row)
                await repository.set_telegram_language(session, telegram_user_id, code)
        except Exception:  # noqa: BLE001 - a language never stops an answer
            logger.warning(
                "language of user %s not recorded", telegram_user_id, exc_info=True
            )
            return match_locale(code) or self._default_locale
        return chosen or match_locale(code) or self._default_locale

    def locale_for(self, language_code: str | None) -> str:
        """The interface language for somebody nothing is known of."""
        return match_locale((language_code or "").strip()) or self._default_locale

    async def remember_language(self, telegram_user_id: int, language: str) -> None:
        """Note a lyrics language the user asked for once (best effort)."""
        code = normalize_language_code(language)
        if not _LANGUAGE_CODE.fullmatch(code):
            return
        try:
            async with self._session_factory() as session:
                await repository.update_user_settings(
                    session, telegram_user_id, {}, recent_language=code
                )
        except Exception:  # noqa: BLE001 - only the order of a picker
            logger.warning(
                "recent language of user %s not recorded",
                telegram_user_id,
                exc_info=True,
            )

    def _validated(self, changes: Mapping[str, Any]) -> dict[str, Any]:
        """The extensions' changes as their models accept them."""
        result: dict[str, Any] = {}
        for key, value in changes.items():
            if value is None:
                result[key] = None
                continue
            model = self._owner_of[key].model
            try:
                parsed = model.model_validate({key: value})
            except ValidationError as error:
                message = error.errors()[0].get("msg", "invalid value")
                raise InvalidSettingError(f"{key}: {message}") from error
            result[key] = getattr(parsed, key)
        return result

    def _defaults(self, row: Any) -> dict[str, Any]:
        defaults = server_defaults(
            self._settings,
            followed_locale(row, self._settings),
            resolve_locale(row, self._settings),
        )
        for item in self._extensions:
            extension_defaults = item.defaults()
            defaults.update({key: extension_defaults.get(key) for key in item.keys})
        return defaults

    def _resolve(self, row: Any) -> EffectiveSettings:
        """Combine the stored row, the defaults and the locks."""
        defaults = self._defaults(row)
        locked = locked_settings(self._settings)
        stored = {key: getattr(row, key, None) for key in SETTING_KEYS}
        stored[INTERFACE_LANGUAGE] = chosen_locale(row)
        if stored[THEME] == THEME_TELEGRAM:
            stored[THEME] = None
        extension_stored = getattr(row, "extension_settings", None) or {}
        stored.update({key: extension_stored.get(key) for key in self._owner_of})
        values = {
            key: defaults[key] if stored[key] is None else stored[key]
            for key in self._keys
        }
        if TRANSLATION in locked:
            values[TRANSLATION] = TRANSLATION_OFF
        if WEEKLY_ALBUM in locked:
            values[WEEKLY_ALBUM] = False
        customized = tuple(key for key in self._keys if stored[key] is not None)
        return EffectiveSettings(
            values=values,
            defaults=defaults,
            customized=customized,
            locked=locked,
            recent_languages=tuple(getattr(row, "recent_languages", None) or ()),
        )
