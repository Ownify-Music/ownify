"""Request/response models: who asks, their settings and language."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.lyrics.language import normalize_language_code
from app.user_settings.locale import INTERFACE_LOCALES

_LANGUAGE_CODE_RE = re.compile(r"^[a-z]{2}$")


class TmaUserResponse(BaseModel):
    """The validated Telegram user extracted from initData."""

    id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    photo_url: str | None = None
    is_premium: bool = False


class TmaLibraryStats(BaseModel):
    """Library counters sourced from Navidrome (Subsonic reads)."""

    artists: int
    albums: int
    tracks: int


class TmaExtensionsResponse(BaseModel):
    """Response of ``GET /api/v1/tma/extensions``: the extensions that run.

    ``operations`` are the routes they add for programs (``"POST
    /tma/requests"``): a client asks what this server can do and needs to know
    no extension by its name.
    """

    enabled: list[str]
    operations: list[str] = []


class TmaMeResponse(BaseModel):
    """Response of ``GET /api/v1/tma/me`` — the home-screen payload.

    ``library`` is ``null`` when Navidrome is unreachable — the endpoint
    degrades, never 500s.
    """

    user: TmaUserResponse
    library: TmaLibraryStats | None = None
    # the interface language of this user
    locale: str
    dev_mode: bool = False
    version: str
    # little space is left on the disk of the library
    disk_low: bool = False
    is_admin: bool = False
    # for links to the bot; null until the bot has started once
    bot_username: str | None = None
    # whether there is anybody to share with
    several_people: bool = False


class TmaSettingsPatch(BaseModel):
    """Body of ``PATCH /api/v1/tma/settings``: any subset of the settings.

    ``null`` resets a setting to the server default; a key left out is not
    touched. The extensions' settings come as further keys; the settings
    service validates them and refuses unknown keys (``422``).
    """

    model_config = ConfigDict(extra="allow")

    translation: Literal["auto", "manual"] | None = None
    target_language: str | None = Field(default=None, max_length=32)
    lyrics_mode: Literal["translated", "bilingual"] | None = None
    cjk_romanize: bool | None = None
    theme: Literal["system", "light", "dark"] | None = None
    # a locale of the interface; null = follow Telegram
    interface_language: str | None = Field(default=None, max_length=35)
    weekly_album: bool | None = None
    notify_lyrics: bool | None = None
    notify_scans: bool | None = None
    # from hour to hour in the time zone of the server, "23-08", or "off"
    quiet_hours: str | None = Field(
        default=None, pattern=r"^(off|([01]\d|2[0-3])-([01]\d|2[0-3]))$"
    )

    @field_validator("quiet_hours")
    @classmethod
    def _some_hours(cls, value: str | None) -> str | None:
        if value and value[:2] == value[3:]:
            raise ValueError("quiet_hours must end at another hour")
        return value

    @field_validator("target_language")
    @classmethod
    def _language_code(cls, value: str | None) -> str | None:
        """A two-letter ISO 639-1 code, also given as ``jp`` or ``Russian``."""
        if value is None:
            return None
        code = normalize_language_code(value)
        if not _LANGUAGE_CODE_RE.fullmatch(code):
            raise ValueError("target_language must be a two-letter language code")
        return code

    @field_validator("interface_language")
    @classmethod
    def _interface_language(cls, value: str | None) -> str | None:
        """A language Ownify has an interface in."""
        if value is not None and value not in INTERFACE_LOCALES:
            raise ValueError(
                f"interface_language must be one of {', '.join(INTERFACE_LOCALES)}"
            )
        return value

    def changes(self) -> dict[str, Any]:
        """The settings the body names (explicit ``null`` included)."""
        changed = {
            key: getattr(self, key)
            for key in self.model_fields_set
            if key in type(self).model_fields
        }
        changed.update(self.model_extra or {})
        return changed


class SettingsPatch(TmaSettingsPatch):
    """Body of ``PATCH /api/v1/settings``: the acting user plus the changes."""

    telegram_user_id: int

    def changes(self) -> dict[str, Any]:
        """The settings the body names, without the acting user."""
        changed = super().changes()
        changed.pop("telegram_user_id", None)
        return changed


class SettingsResponse(BaseModel):
    """A user's effective settings (``GET`` / ``PATCH`` settings)."""

    values: dict[str, Any]
    defaults: dict[str, Any]
    customized: list[str]
    locked: dict[str, str]
    # lyrics languages the user asked for, newest first
    recent_languages: list[str] = Field(default_factory=list)


class LocaleReport(BaseModel):
    """Body of ``PUT /api/v1/users/{telegram_user_id}/locale``."""

    # as Telegram reports it (an IETF tag); null when it reports none
    language_code: str | None = Field(default=None, max_length=35)
    name: str | None = Field(default=None, max_length=256)
    username: str | None = Field(default=None, max_length=64)


class LocaleResponse(BaseModel):
    """The interface language to answer the user in."""

    locale: str
