"""Search in the request history: spellings, words, statuses, pages, speed."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import Request
from app.library.history_search import find_history, matches, query_words

USER = 7

Factory = async_sessionmaker[AsyncSession]


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'history.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _row(number: int, artist: str | None, album: str | None, **fields: Any) -> Request:
    return Request(
        telegram_user_id=fields.pop("user", USER),
        source_type="link",
        artist_name=artist,
        album_name=album,
        status=fields.pop("status", "completed"),
        created_at=f"2026-12-{number // 1440 + 1:02}T{number // 60 % 24:02}:{number % 60:02}:00+00:00",
        **fields,
    )


async def _names(factory: Factory, query: str | None, **options: Any) -> list[str]:
    async with factory() as session:
        rows, _ = await find_history(session, USER, query=query, **options)
    return [row.artist_name or row.text_query or "" for row in rows]


@pytest.mark.parametrize(
    ("query", "text", "found"),
    [
        ("мещера", "Meschera", True),
        ("meshchera", "Мещера", True),
        ("meshchera", "Meschera", True),
        ("елка", "Ёлка", True),
        ("ёлка", "Елка", True),
        ("sigur ros", "Sigur Rós", True),
        ("computer radio", "Radiohead OK Computer", True),
        ("computer moon", "Radiohead OK Computer", False),
        ("кино", "Radiohead", False),
    ],
)
def test_a_word_is_found_in_any_script(query: str, text: str, found: bool) -> None:
    assert matches((text, None), query_words(query)) is found


def test_a_query_of_one_letter_is_no_query() -> None:
    assert query_words("a") == query_words(" ! ") == query_words(None) == []


async def test_every_text_of_a_request_is_searched(factory: Factory) -> None:
    async with factory() as session:
        session.add_all(
            [
                _row(1, "Radiohead", "OK Computer"),
                _row(2, "Кино", "Группа крови", track_title="Перемен"),
                _row(3, None, None, text_query="radiohead creep", status="failed"),
                _row(4, "Radiohead", "Kid A", user=8),
            ]
        )
        await session.commit()

    assert await _names(factory, "radiohead") == ["radiohead creep", "Radiohead"]
    assert await _names(factory, "radiohead computer") == ["Radiohead"]
    assert await _names(factory, "peremen") == ["Кино"]
    assert await _names(factory, "r") == ["radiohead creep", "Кино", "Radiohead"]


async def test_the_status_narrows_the_list(factory: Factory) -> None:
    async with factory() as session:
        session.add_all(
            [
                _row(1, "A1", "x", status="failed"),
                _row(2, "A2", "x", status="processing_lyrics"),
                _row(3, "A3", "x", status="completed_partial"),
            ]
        )
        await session.commit()

    assert await _names(factory, None, status="failed") == ["A1"]
    assert await _names(factory, None, status="active") == ["A2"]
    assert await _names(factory, "a3", status="completed_partial") == ["A3"]
    assert await _names(factory, "a3", status="failed") == []


async def test_pages_count_the_matches(factory: Factory) -> None:
    async with factory() as session:
        session.add_all(_row(i, f"Band {i}", "Album") for i in range(5))
        session.add(_row(9, "Other", "Thing"))
        await session.commit()
        rows, total = await find_history(
            session, USER, query="album", limit=2, offset=2
        )
        everything, count = await find_history(session, USER, limit=4)

    assert ([row.artist_name for row in rows], total) == (["Band 2", "Band 1"], 5)
    assert (len(everything), count) == (4, 6)


async def test_ten_thousand_requests_are_searched_quickly(factory: Factory) -> None:
    artists = ("Radiohead", "Мещера", "Sigur Rós", "Кино")
    async with factory() as session:
        session.add_all(
            _row(i, f"{artists[i % 4]} {i}", f"Album number {i}") for i in range(10_000)
        )
        await session.commit()

    async with factory() as session:
        started = time.perf_counter()
        rows, total = await find_history(session, USER, query="meschera album")
        elapsed = time.perf_counter() - started

    assert (len(rows), total) == (20, 2500)
    print(f"searched in {elapsed * 1000:.0f} ms")
    # the target is 200 ms on the server; test machines are shared and slower
    assert elapsed < 1.0
