"""The settings one lyrics run uses, resolved once at its start.

A run follows its owner's settings (``user_settings`` domain, reached through
the injected :class:`SettingsSource`), falls back to the ``.env`` values the
service was built with, and a retranslate / retry override wins over both for
that run. A settings change applies to the next run, never one in progress.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Protocol

from app.lyrics.language import normalize_language_code

logger = logging.getLogger(__name__)

_VALID_MODES = ("translated", "bilingual")
_TRANSLATION_AUTO = "auto"


class SettingsSource(Protocol):
    """What the run needs from the settings domain: a user's values."""

    async def effective(self, telegram_user_id: int) -> Any:
        """Return an object whose ``values`` maps setting keys to values."""
        ...


@dataclass(frozen=True)
class RunSettings:
    """Target language, mode, automatic translation and romanization of a run."""

    target_language: str
    mode: str
    translate_automatically: bool
    cjk_romanize: bool


async def resolve_run_settings(
    source: SettingsSource | None,
    telegram_user_id: int,
    defaults: RunSettings,
    overrides: Mapping[str, Any] | None,
) -> RunSettings:
    """The owner's settings over ``defaults``, then the run's overrides.

    A failing settings read never stops the run: the defaults are used and a
    WARNING is logged.
    """
    run = defaults
    if source is not None:
        try:
            values = (await source.effective(int(telegram_user_id))).values
            run = RunSettings(
                target_language=normalize_language_code(values["target_language"]),
                mode=values["lyrics_mode"],
                translate_automatically=values["translation"] == _TRANSLATION_AUTO,
                cjk_romanize=bool(values["cjk_romanize"]),
            )
        except Exception:  # noqa: BLE001 - settings must never break a run
            logger.warning(
                "lyrics pipeline: settings of user %s unavailable; using defaults",
                telegram_user_id,
                exc_info=True,
            )
    return apply_overrides(run, overrides)


def apply_overrides(
    run: RunSettings, overrides: Mapping[str, Any] | None
) -> RunSettings:
    """Apply validated per-run overrides (``target_language``, ``mode``)."""
    if not overrides:
        return run
    raw_language = overrides.get("target_language")
    if isinstance(raw_language, str) and raw_language.strip():
        run = replace(run, target_language=normalize_language_code(raw_language))
    elif raw_language is not None:
        logger.warning(
            "lyrics pipeline: ignoring invalid target_language override %r",
            raw_language,
        )
    raw_mode = overrides.get("mode")
    if isinstance(raw_mode, str) and raw_mode in _VALID_MODES:
        run = replace(run, mode=raw_mode)
    elif raw_mode is not None:
        logger.warning("lyrics pipeline: ignoring invalid mode override %r", raw_mode)
    return run
