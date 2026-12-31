"""Unit tests for the multi-provider lyrics service."""

from __future__ import annotations

import logging
import sys
import time
import types
from collections.abc import Callable
from typing import Any

import pytest

from app.config import Settings
from app.core import journal
from app.db.lyrics_statuses import LYRICS_PLAIN, LYRICS_SYNCED
from app.lyrics.lyrics_provider import LyricsProvider, LyricsResult

_LRC = "[00:12.34]Hello\n[00:20.00]World"
_PLAIN = "Hello\nWorld"
_LOGGER = "app.lyrics.lyrics_provider"


async def _synced(
    provider: LyricsProvider, artist: str, track: str
) -> LyricsResult | None:
    return (await provider._search(f"{artist} {track}", plain_only=False)).result


async def _plain(
    provider: LyricsProvider, artist: str, track: str
) -> LyricsResult | None:
    return (await provider._search(f"{artist} {track}", plain_only=True)).result


class _FakeSyncedlyrics(types.ModuleType):
    """Standalone stand-in for the syncedlyrics module."""

    def __init__(self, behavior: Callable[..., Any]) -> None:
        super().__init__("syncedlyrics")
        self.calls: list[dict[str, Any]] = []
        self._behavior = behavior

    def search(self, search_term: str, **kwargs: Any) -> Any:
        self.calls.append({"search_term": search_term, **kwargs})
        return self._behavior(**self.calls[-1])


def _install(
    monkeypatch: pytest.MonkeyPatch,
    behavior: Callable[..., Any],
) -> _FakeSyncedlyrics:
    """Inject a fake ``syncedlyrics`` module into ``sys.modules``."""
    fake = _FakeSyncedlyrics(behavior)
    monkeypatch.setitem(sys.modules, "syncedlyrics", fake)
    return fake


def _settings(monkeypatch: pytest.MonkeyPatch, timeout: str = "20") -> Settings:
    """Build Settings with deterministic lyrics-provider variables."""
    monkeypatch.setenv("LYRICS_PROVIDERS", "")
    monkeypatch.setenv("LYRICS_PROVIDER_TIMEOUT", timeout)
    return Settings()


# ─── Settings wiring ──────────────────────────────────────────────────────────


def test_init_reads_providers_and_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LYRICS_PROVIDERS", "Musixmatch, lrclib,lrclib")
    monkeypatch.setenv("LYRICS_PROVIDER_TIMEOUT", "7")

    provider = LyricsProvider(Settings())

    assert provider.providers == ("musixmatch", "lrclib")
    assert provider.timeout == 7.0


def test_init_defaults_to_library_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LYRICS_PROVIDERS", "")
    monkeypatch.setenv("LYRICS_PROVIDER_TIMEOUT", "20")

    provider = LyricsProvider(Settings())

    assert provider.providers == ()
    assert provider.timeout == 20.0


@pytest.mark.asyncio
async def test_providers_are_asked_one_by_one_until_one_has_the_lyrics(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("LYRICS_PROVIDERS", "genius, lrclib, musixmatch, netease, no")

    def answer(providers: list[str], **_: Any) -> str | None:
        if providers == ["musixmatch"]:
            logging.getLogger("syncedlyrics").error("Musixmatch is down")
        return _LRC if providers == ["netease"] else None

    fake = _install(monkeypatch, answer)
    events: list[tuple[str, dict[str, Any], str | None]] = []
    remove = journal.add_reader(
        lambda event, fields: events.append(
            (event, dict(fields), journal.current_work().request_id)
        )
    )
    provider = LyricsProvider(Settings())
    assert "unknown and skipped: no" in caplog.text

    with journal.working_on(request_id="r1"):
        result = await _synced(provider, "Radiohead", "Airbag")
    remove()

    # in the library's order, not in the one of the setting
    assert [call["providers"] for call in fake.calls] == [
        ["musixmatch"],
        ["lrclib"],
        ["netease"],
    ]
    assert result is not None and result.provider == "netease"
    assert events == [
        ("lyrics_search", {"provider": "musixmatch", "result": "failed"}, "r1"),
        ("lyrics_search", {"provider": "lrclib", "result": "nothing"}, "r1"),
        ("lyrics_search", {"provider": "netease", "result": "found"}, "r1"),
    ]


# ─── get_synced ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_synced_found_returns_synced_result(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake = _install(monkeypatch, lambda **_: _LRC)
    provider = LyricsProvider(_settings(monkeypatch))

    with caplog.at_level(logging.INFO, logger=_LOGGER):
        result = await _synced(provider, "Radiohead", "Airbag")

    assert result == LyricsResult(kind=LYRICS_SYNCED, text=_LRC, provider="musixmatch")
    assert fake.calls == [
        {
            "search_term": "Radiohead Airbag",
            "providers": ["musixmatch"],
            "synced_only": True,
            "enhanced": True,
        }
    ]
    assert "kind=synced" in caplog.text
    assert "provider=musixmatch" in caplog.text


@pytest.mark.asyncio
async def test_get_synced_miss_and_empty_return_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(monkeypatch, lambda **_: None)
    provider = LyricsProvider(_settings(monkeypatch))
    assert await _synced(provider, "Radiohead", "Airbag") is None

    _install(monkeypatch, lambda **_: "   ")
    assert await _synced(provider, "Radiohead", "Airbag") is None


# ─── get_plain ────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_plain_found_returns_plain_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, lambda **_: _PLAIN)
    provider = LyricsProvider(_settings(monkeypatch))

    result = await _plain(provider, "Radiohead", "Airbag")

    assert result == LyricsResult(kind=LYRICS_PLAIN, text=_PLAIN, provider="musixmatch")
    assert fake.calls == [
        {
            "search_term": "Radiohead Airbag",
            "providers": ["musixmatch"],
            "plain_only": True,
        }
    ]


# ─── get_best ─────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_best_prefers_synced_over_plain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, lambda **_: _LRC)
    provider = LyricsProvider(_settings(monkeypatch))

    result = await provider.get_best("Radiohead", "Airbag", "OK Computer", 285)

    assert result is not None
    assert result.kind == LYRICS_SYNCED
    assert len(fake.calls) == 1


@pytest.mark.asyncio
async def test_get_best_falls_back_to_plain_when_synced_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def behavior(**kwargs: Any) -> str | None:
        return _PLAIN if kwargs.get("plain_only") else None

    fake = _install(monkeypatch, behavior)
    provider = LyricsProvider(_settings(monkeypatch))

    result = await provider.get_best("Radiohead", "Airbag", "OK Computer", 285)

    assert result is not None
    assert result.kind == LYRICS_PLAIN
    # all five for synced lyrics, then the first for plain ones
    assert [call.get("plain_only", False) for call in fake.calls] == [
        *[False] * 5,
        True,
    ]


@pytest.mark.asyncio
async def test_get_best_returns_none_when_nothing_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, lambda **_: None)
    provider = LyricsProvider(_settings(monkeypatch))

    result = await provider.get_best("Radiohead", "Airbag", "OK Computer", 285)

    assert result is None
    assert len(fake.calls) == 10


# ─── Failure handling ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_exception_degrades_to_none(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def boom(**_: Any) -> Any:
        raise RuntimeError("all providers down")

    _install(monkeypatch, boom)
    provider = LyricsProvider(_settings(monkeypatch))

    with caplog.at_level(logging.WARNING, logger=_LOGGER):
        synced = await _synced(provider, "Radiohead", "Airbag")
        best = await provider.get_best("Radiohead", "Airbag", "OK Computer", 285)

    assert synced is None
    assert best is None
    assert "lyrics search failed" in caplog.text


@pytest.mark.asyncio
async def test_timeout_cancels_search_and_returns_none(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def slow(**_: Any) -> Any:
        time.sleep(0.5)
        return _LRC

    _install(monkeypatch, slow)
    provider = LyricsProvider(_settings(monkeypatch, timeout="0"))

    with caplog.at_level(logging.WARNING, logger=_LOGGER):
        result = await _synced(provider, "Radiohead", "Airbag")

    assert result is None
    assert "timed out" in caplog.text


# ─── Search flags ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_synced_search_passes_synced_only_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, lambda **_: None)
    provider = LyricsProvider(_settings(monkeypatch))

    await _synced(provider, "Radiohead", "Airbag")

    assert fake.calls[0]["search_term"] == "Radiohead Airbag"
    assert fake.calls[0]["synced_only"] is True
    assert "plain_only" not in fake.calls[0]


@pytest.mark.asyncio
async def test_plain_search_passes_plain_only_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, lambda **_: None)
    provider = LyricsProvider(_settings(monkeypatch))

    await _plain(provider, "Radiohead", "Airbag")

    assert fake.calls[0]["search_term"] == "Radiohead Airbag"
    assert fake.calls[0]["plain_only"] is True
    assert "synced_only" not in fake.calls[0]


# ─── Dedicated search threads ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_runs_on_a_daemon_thread_outside_the_default_executor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import threading

    seen: list[threading.Thread] = []

    def record(**_: Any) -> Any:
        seen.append(threading.current_thread())
        return _LRC

    async def _no_default_executor(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("syncedlyrics must not use asyncio.to_thread")

    _install(monkeypatch, record)
    monkeypatch.setattr(
        "app.lyrics.lyrics_provider.asyncio.to_thread", _no_default_executor
    )
    provider = LyricsProvider(_settings(monkeypatch))

    result = await _synced(provider, "Radiohead", "Airbag")

    assert result is not None
    assert seen[0] is not threading.main_thread()
    assert seen[0].daemon is True
    assert seen[0].name == "lyrics-search"


@pytest.mark.asyncio
async def test_hung_searches_hold_at_most_the_search_slots(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import asyncio
    import threading

    from app.lyrics import lyrics_provider as provider_module

    release = threading.Event()

    def hang(**_: Any) -> Any:
        release.wait(5)
        return _LRC

    fake = _install(monkeypatch, hang)
    provider = LyricsProvider(_settings(monkeypatch))
    provider._timeout = 0.2

    try:
        for _ in range(provider_module.SEARCH_THREADS):
            assert await _synced(provider, "A", "T") is None
        # every slot is held by a hung thread: the next search waits and
        # times out without starting another thread
        assert await _synced(provider, "A", "T") is None
        assert len(fake.calls) == provider_module.SEARCH_THREADS
    finally:
        release.set()

    for _ in range(50):
        if provider._slots._value == provider_module.SEARCH_THREADS:
            break
        await asyncio.sleep(0.02)
    provider._timeout = 5.0
    assert await _synced(provider, "A", "T") is not None


@pytest.mark.asyncio
async def test_times_of_words_come_along(monkeypatch: pytest.MonkeyPatch) -> None:
    # as the library writes them: a space around every word and every space
    raw = (
        "[00:01.00] <00:01.00> All <00:01.40>   <00:01.50> ni <00:01.80> ght \n"
        "[00:03.00] <00:03.00> gone \n"
    )
    _install(monkeypatch, lambda **_: raw)
    provider = LyricsProvider(_settings(monkeypatch))

    result = await _synced(provider, "A", "B")

    assert result is not None and result.words is not None
    assert result.text == "[00:01.00] All night\n[00:03.00] gone\n"
    assert result.words.splitlines()[0] == (
        "[00:01.00]<00:01.00>All <00:01.50>ni<00:01.80>ght<00:02.80>"
    )


async def test_a_text_no_song_has_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, lambda **_: "[00:01.00] a\n" * 100_000)
    provider = LyricsProvider(_settings(monkeypatch))
    assert await _synced(provider, "Radiohead", "Airbag") is None
