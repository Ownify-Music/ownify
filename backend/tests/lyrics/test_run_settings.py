"""The settings of one lyrics run: owner's values over defaults, overrides last."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.lyrics.run_settings import RunSettings, apply_overrides, resolve_run_settings

_DEFAULTS = RunSettings(
    target_language="ru",
    mode="translated",
    translate_automatically=True,
    cjk_romanize=False,
)


class _Source:
    def __init__(
        self, values: dict[str, Any] | None = None, fail: bool = False
    ) -> None:
        self.values = values or {}
        self.fail = fail
        self.calls: list[int] = []

    async def effective(self, telegram_user_id: int) -> Any:
        self.calls.append(telegram_user_id)
        if self.fail:
            raise RuntimeError("database is locked")
        return SimpleNamespace(values=self.values)


_MANUAL_DE = {
    "translation": "manual",
    "target_language": "de",
    "lyrics_mode": "bilingual",
    "cjk_romanize": True,
}


@pytest.mark.asyncio
async def test_the_owner_settings_replace_the_defaults() -> None:
    source = _Source(_MANUAL_DE)

    run = await resolve_run_settings(source, 42, _DEFAULTS, None)

    assert source.calls == [42]
    assert run == RunSettings(
        target_language="de",
        mode="bilingual",
        translate_automatically=False,
        cjk_romanize=True,
    )


@pytest.mark.asyncio
async def test_the_master_switch_value_off_is_not_automatic() -> None:
    run = await resolve_run_settings(
        _Source({**_MANUAL_DE, "translation": "off"}), 42, _DEFAULTS, None
    )
    assert run.translate_automatically is False


@pytest.mark.asyncio
async def test_overrides_win_over_the_owner_settings() -> None:
    run = await resolve_run_settings(
        _Source(_MANUAL_DE),
        42,
        _DEFAULTS,
        {"target_language": "JP", "mode": "translated"},
    )

    assert (run.target_language, run.mode) == ("ja", "translated")
    assert run.cjk_romanize is True


@pytest.mark.asyncio
async def test_without_a_source_or_on_failure_the_defaults_are_used() -> None:
    assert await resolve_run_settings(None, 42, _DEFAULTS, None) == _DEFAULTS
    assert (
        await resolve_run_settings(_Source(fail=True), 42, _DEFAULTS, None) == _DEFAULTS
    )


def test_invalid_overrides_are_ignored() -> None:
    assert apply_overrides(_DEFAULTS, {"target_language": " ", "mode": "karaoke"}) == (
        _DEFAULTS
    )
