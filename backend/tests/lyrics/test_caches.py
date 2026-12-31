"""The caches of found lyrics and of translations."""

from __future__ import annotations

import logging
import sys
import types
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.api.deps import verify_internal_token
from app.api.v1.caches import router
from app.config import get_settings
from app.core.problems import register_problem_handlers
from app.db import repository
from app.db.models import Base, CachedLyrics, CachedTranslation, Request, Track
from app.lyrics.glossary import Glossary
from app.lyrics.llm_client import LlmBudget
from app.lyrics.lyrics_cache import CacheUse, LyricsCache
from app.lyrics.lyrics_provider import LyricsProvider
from app.lyrics.prompts import PromptSong
from app.lyrics.track_lyrics import TrackLyricsProcessor
from app.lyrics.translation_cache import TranslationCache
from app.lyrics.translator import LyricsTranslator

LRC = "[00:01.00] Hello\n[00:02.00] World"
PLAIN = "Hello\nWorld"
SONG = ("Band", "Song", "Album", 200)


@pytest.fixture
async def sessions(
    tmp_path: Path,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class Library(types.ModuleType):
    """``syncedlyrics`` with prepared answers; ``failing`` logs an error."""

    def __init__(self) -> None:
        super().__init__("syncedlyrics")
        self.synced: Any = None
        self.plain: Any = None
        self.failing = False
        self.calls = 0

    def search(
        self, search_term: str, providers: list[str], plain_only: bool = False, **_: Any
    ) -> Any:
        # one search asks the providers one by one, this one first
        self.calls += providers == ["musixmatch"]
        if self.failing:
            logging.getLogger("syncedlyrics").error("Lrclib could not be reached")
        return self.plain if plain_only else self.synced


@pytest.fixture
def library(monkeypatch: pytest.MonkeyPatch) -> Library:
    fake = Library()
    monkeypatch.setitem(sys.modules, "syncedlyrics", fake)
    return fake


def _provider(
    sessions: async_sessionmaker[AsyncSession], *, days: int = 30, sources: Any = ()
) -> LyricsProvider:
    return LyricsProvider(get_settings(), sources, LyricsCache(sessions, days))


async def _age(sessions: async_sessionmaker[AsyncSession], days: float) -> None:
    moment = (datetime.now(UTC) - timedelta(days=days)).isoformat()
    async with sessions() as session:
        await session.execute(update(CachedLyrics).values(fetched_at=moment))
        await session.commit()


# ─── Lyrics ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("kind", ["synced", "plain"])
async def test_found_lyrics_are_searched_once(sessions, library, kind: str) -> None:
    setattr(library, kind, LRC if kind == "synced" else PLAIN)
    provider = _provider(sessions)
    first = await provider.get_best(*SONG)
    asked = library.calls
    again = await provider.get_best("BAND", "Song!", "album", 205)
    assert first is not None and first.kind == kind
    assert again == first
    assert library.calls == asked


async def test_nothing_found_counts_for_a_day(sessions, library) -> None:
    provider = _provider(sessions)
    assert await provider.get_best(*SONG) is None
    assert await provider.get_best(*SONG) is None
    assert library.calls == 2
    await _age(sessions, 1.1)
    library.synced = LRC
    assert await provider.get_best(*SONG) is not None


async def test_found_lyrics_get_old(sessions, library) -> None:
    library.synced = LRC
    provider = _provider(sessions)
    await provider.get_best(*SONG)
    await _age(sessions, 29)
    await provider.get_best(*SONG)
    assert library.calls == 1
    await _age(sessions, 31)
    await provider.get_best(*SONG)
    assert library.calls == 2


async def test_a_failed_search_is_no_answer(sessions, library) -> None:
    library.failing = True
    provider = _provider(sessions)
    assert await provider.get_best(*SONG) is None
    library.plain = PLAIN
    # synced lyrics may exist where nobody could be asked
    assert (await provider.get_best(*SONG)).kind == "plain"
    library.failing, library.synced = False, LRC
    assert (await provider.get_best(*SONG)).kind == "synced"


async def test_another_length_is_another_recording(sessions, library) -> None:
    library.synced = LRC
    provider = _provider(sessions)
    await provider.get_best(*SONG)
    await provider.get_best("Band", "Song", "Album", 211)
    assert library.calls == 2
    await provider.get_best("Band", "Song", "Album", None)
    assert library.calls == 2


async def test_a_repeat_searches_again_and_replaces(sessions, library) -> None:
    provider = _provider(sessions)
    assert await provider.get_best(*SONG) is None
    library.synced = LRC
    assert await provider.get_best(*SONG) is None
    assert await provider.get_best(*SONG, use=CacheUse.FOUND) is not None
    asked = library.calls
    await provider.get_best(*SONG, use=CacheUse.FOUND)
    assert library.calls == asked
    library.synced = LRC + "\n[00:03.00] Better"
    better = await provider.get_best(*SONG, use=CacheUse.SKIP)
    assert (await provider.get_best(*SONG)).text == better.text


async def test_a_source_is_asked_before_the_cache(sessions, library) -> None:
    library.synced = LRC
    from_source = SimpleNamespace(kind="synced", text="[00:01.00] Own")

    class Source:
        async def fetch(self, _reference: Any) -> Any:
            return from_source

    await _provider(sessions).get_best(*SONG)
    found = await _provider(sessions, sources=[Source()]).get_best(
        *SONG, source=("any", "1")
    )
    assert found is from_source


async def test_the_cache_can_be_off(sessions, library) -> None:
    library.synced = LRC
    provider = _provider(sessions, days=0)
    await provider.get_best(*SONG)
    await provider.get_best(*SONG)
    assert library.calls == 2
    async with sessions() as session:
        assert (await session.execute(select(CachedLyrics))).first() is None


async def test_outdated_rows_are_deleted(sessions) -> None:
    cache = LyricsCache(sessions, 30)
    await cache.store("a", "found", "", None, kind="synced", text=LRC)
    await cache.store("a", "nothing", "", None, kind="none")
    assert await cache.prune() == 0
    await _age(sessions, 2)
    assert await cache.prune() == 1
    await _age(sessions, 31)
    assert await cache.prune() == 1


async def test_a_broken_database_does_not_stop_the_search(tmp_path, library) -> None:
    library.synced = LRC
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'empty.db'}")
    provider = _provider(async_sessionmaker(engine))
    assert await provider.get_best(*SONG) is not None
    await engine.dispose()


# ─── Translations ────────────────────────────────────────────────────────────


class Model:
    """The LLM client: prepared answers, the budget taken per call."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.calls = 0

    async def chat_completion(self, *_: Any, budget: Any = None, **__: Any) -> str:
        self.calls += 1
        if budget is not None:
            assert budget.try_take()
        return self.answers.pop(0)


def _translator(model: Model, sessions: Any, *, enabled: bool = True) -> Any:
    cache = TranslationCache(sessions, enabled=enabled)
    return LyricsTranslator(model, "test", cache=cache)  # type: ignore[arg-type]


async def test_a_translation_is_asked_for_once(sessions) -> None:
    model = Model("1. Привет\n2. Мир", "1. Hallo\n2. Welt")
    translator = _translator(model, sessions)
    budget = LlmBudget(1)
    first = await translator.translate_synced_detailed(LRC, "ru", budget=budget)
    # the budget is spent, the answer is remembered
    assert first == await translator.translate_synced_detailed(LRC, "ru", budget=budget)
    assert budget.used == model.calls == 1
    german, _ = await translator.translate_synced_detailed(LRC, "de")
    assert "Hallo" in german


async def test_a_new_term_asks_again_only_for_the_songs_with_it(
    sessions, tmp_path: Path
) -> None:
    model = Model("1. Привет\n2. Мир", "1. Привет\n2. Свет")
    translator = _translator(model, sessions)
    glossary = Glossary(sessions, tmp_path)

    async def translate(lyrics: str) -> str:
        song = PromptSong("Band", "", "", await glossary.terms_in("Band", "ru", lyrics))
        text, _ = await translator.translate_synced_detailed(lyrics, "ru", song=song)
        return text

    before = await translate(LRC)
    for original in ("worlds", "World"):
        await glossary.save(
            artist="Band",
            language="ru",
            original=original,
            translation="свет",
            note=None,
            telegram_user_id=7,
        )
        after = await translate(LRC)
        assert (after != before, model.calls) == (
            (False, 1) if original == "worlds" else (True, 2)
        )


async def test_plain_translations_are_remembered_too(sessions) -> None:
    model = Model("Hello / Привет\nWorld / Мир")
    translator = _translator(model, sessions)
    first = await translator.translate_plain(PLAIN, "ru", "bilingual")
    assert first == await translator.translate_plain(PLAIN, "ru", "bilingual")
    assert model.calls == 1


async def test_asking_again_replaces_the_translation(sessions) -> None:
    model = Model("1. Привет\n2. Мир", "1. Здравствуй\n2. Мир")
    translator = _translator(model, sessions)
    await translator.translate_synced_detailed(LRC, "ru")
    fresh, _ = await translator.translate_synced_detailed(LRC, "ru", fresh=True)
    remembered, _ = await translator.translate_synced_detailed(LRC, "ru")
    assert "Здравствуй" in fresh and remembered == fresh


@pytest.mark.parametrize(
    "answers",
    [
        # a line is missing
        ("1. Привет", "1. Привет\n2. Мир"),
        # accepted only after the corrective message
        ("Sure!", "1. Привет\n2. Мир", "1. Привет\n2. Мир"),
    ],
)
async def test_doubtful_answers_are_not_remembered(sessions, answers) -> None:
    model = Model(*answers)
    translator = _translator(model, sessions)
    await translator.translate_synced_detailed(LRC, "ru")
    await translator.translate_synced_detailed(LRC, "ru")
    assert not model.answers


async def test_translations_need_not_be_remembered(sessions) -> None:
    model = Model("1. Привет\n2. Мир", "1. Привет\n2. Мир")
    translator = _translator(model, sessions, enabled=False)
    await translator.translate_synced_detailed(LRC, "ru")
    await translator.translate_synced_detailed(LRC, "ru")
    assert model.calls == 2


# ─── A track of a request ────────────────────────────────────────────────────


async def test_what_a_repeat_of_the_user_asks_again(
    sessions, library, tmp_path: Path
) -> None:
    library.synced = LRC
    ru, en = "1. Привет\n2. Мир", "1. Bonjour\n2. Monde"
    model = Model(ru, en, ru)
    processor = TrackLyricsProcessor(
        sessions,
        _provider(sessions),
        _translator(model, sessions),
        translation_enabled=True,
        detect_language_enabled=False,
        low_quality_ratio=0.3,
        cjk_romanize=False,
    )
    async with sessions() as session:
        request = Request(telegram_user_id=1, source_type="text", status="completed")
        session.add(request)
        await session.flush()
        track = Track(
            request_id=request.id, title="Song", file_path=str(tmp_path / "1.flac")
        )
        session.add(track)
        await session.commit()
        track_id = track.id

    async def run(language: str) -> tuple[int, int]:
        """Searches and model calls of a run the user asked for."""
        before = library.calls, model.calls
        async with sessions() as session:
            reset = await repository.reset_track_for_retry(session, track_id, True)
            await repository.commit_lyrics_reset(session, reset)
        record = {"id": track_id, "title": "Song", "artist_name": "Band"}
        status = await processor.process(
            record, language, "translated", LlmBudget(0), is_retranslate=True
        )
        assert status == "translated"
        return library.calls - before[0], model.calls - before[1]

    assert await run("ru") == (1, 1)
    # another language: the lyrics are known
    assert await run("fr") == (0, 1)
    # back: both are known
    assert await run("ru") == (0, 0)
    # the same once more: the result was not good
    assert await run("ru") == (1, 1)
    # a run that kept the original is not a translation to improve
    async with sessions() as session:
        await repository.update_track_lyrics_result(session, track_id, "failed")
    assert await run("ru") == (0, 0)


# ─── /clearcache ─────────────────────────────────────────────────────────────


@pytest.fixture
async def client(sessions, monkeypatch) -> AsyncIterator[AsyncClient]:
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "7,8")
    get_settings.cache_clear()
    app = FastAPI()
    register_problem_handlers(app)
    app.include_router(router)
    app.dependency_overrides[verify_internal_token] = lambda: None
    app.state.caches = {
        "lyrics": LyricsCache(sessions, 30),
        "translations": TranslationCache(sessions),
    }
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    get_settings.cache_clear()


async def test_the_owner_empties_a_cache(client, sessions) -> None:
    await LyricsCache(sessions, 30).store("a", "b", "", None, kind="none")
    await TranslationCache(sessions).store("k", model="m", answer="a")
    answer = await client.delete("/caches/lyrics", params={"telegram_user_id": 7})
    assert answer.json() == {"removed": 1}
    async with sessions() as session:
        assert (await session.execute(select(CachedTranslation))).first()
    answer = await client.delete("/caches/translations", params={"telegram_user_id": 7})
    assert answer.json() == {"removed": 1}


async def test_nobody_else_empties_a_cache(client) -> None:
    answer = await client.delete("/caches/lyrics", params={"telegram_user_id": 8})
    assert (answer.status_code, answer.json()["code"]) == (403, "admin_only")
    answer = await client.delete("/caches/music", params={"telegram_user_id": 7})
    assert answer.status_code == 422


async def test_times_of_words_are_remembered(sessions, library) -> None:
    library.synced = "[00:01.00] <00:01.00> Hey <00:01.40>   <00:01.50> you <00:02.00>"
    provider = _provider(sessions)
    first = await provider.get_best(*SONG)
    assert first is not None
    assert first.words == "[00:01.00]<00:01.00>Hey <00:01.50>you<00:02.00>\n"
    assert first.text == "[00:01.00] Hey you\n"
    assert await provider.get_best(*SONG) == first
    assert library.calls == 1
