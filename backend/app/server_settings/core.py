"""The core's settings an administrator may change.

The fields are named like those of :class:`app.config.Settings`; every other
variable stays in ``.env`` only.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.lyrics.language import normalize_language_code
from app.user_settings.locale import INTERFACE_LOCALES, match_locale

# far above any use, far below what a database column holds
MAX_LIMIT = 1_000_000_000
_LANGUAGE_CODE = re.compile(r"[a-z]{2}")


class CoreServerSettings(BaseModel):
    """``None`` = the value of ``.env``."""

    # off: nobody's lyrics are translated
    lyrics_translation_enabled: bool | None = None
    # defaults of people who chose nothing; an empty language is that of the
    # person's interface
    lyrics_target_language: str | None = None
    lyrics_mode: Literal["translated", "bilingual"] | None = None
    lyrics_cjk_romanize: bool | None = None
    # for people whose Telegram speaks a language Ownify does not
    interface_default_language: str | None = None
    # for everybody but administrators; 0 = no limit
    user_max_requests_per_day: int | None = Field(default=None, ge=0, le=MAX_LIMIT)
    user_max_active_requests: int | None = Field(default=None, ge=0, le=MAX_LIMIT)
    user_max_llm_tokens_per_day: int | None = Field(default=None, ge=0, le=MAX_LIMIT)

    # dollars a day for the language model; 0 = no budget
    llm_daily_budget_usd: float | None = Field(default=None, ge=0, le=1_000_000)

    @field_validator("lyrics_target_language")
    @classmethod
    def _lyrics_language(cls, value: str | None) -> str | None:
        if not (value or "").strip():
            return value and ""
        code = normalize_language_code(value or "")
        if not _LANGUAGE_CODE.fullmatch(code):
            raise ValueError("not a two-letter language code")
        return code

    @field_validator("interface_default_language")
    @classmethod
    def _interface_language(cls, value: str | None) -> str | None:
        locale = match_locale(value)
        if value is not None and locale is None:
            raise ValueError(f"not one of {', '.join(INTERFACE_LOCALES)}")
        return locale
