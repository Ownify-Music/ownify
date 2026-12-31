"""The library in numbers: every part on its own, the disk read rarely."""

from __future__ import annotations

from collections.abc import AsyncIterator
from itertools import zip_longest
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.errors import ExternalServiceError
from app.db.base import Base
from app.db.models import Request, Track
from app.library import statistics
from app.library.statistics import LibraryStatistics, audio_sizes


class _Library:
    """The catalog part; ``down`` answers nothing."""

    def __init__(self) -> None:
        self.down = False
        self.genres = [
            {"name": name, "albums": 1, "tracks": tracks}
            for name, tracks in (("A", 1), ("B", 9), ("C", 5), ("D", 5), ("E", 2))
        ] + [{"name": "F", "albums": 3, "tracks": 7}]

    async def get_stats(self) -> dict[str, Any]:
        if self.down:
            raise ExternalServiceError("down")
        return {"artists": 2, "albums": 3, "tracks": 30}

    async def list_genres(self) -> list[dict[str, Any]]:
        if self.down:
            raise ExternalServiceError("down")
        return self.genres


@pytest.fixture
async def session_factory(
    tmp_path: Path,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'stats.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def music(tmp_path: Path) -> Path:
    folder = tmp_path / "music"
    (folder / "A" / ".hidden").mkdir(parents=True)
    for name, size in (("1.flac", 100), ("2.FLAC", 20), ("3.mp3", 3), ("4.opus", 1)):
        (folder / "A" / name).write_bytes(b"x" * size)
    # none of these is a track
    (folder / "A" / "cover.jpg").write_bytes(b"x" * 1000)
    (folder / "A" / "1.lrc").write_bytes(b"x" * 1000)
    (folder / "A" / ".5.flac").write_bytes(b"x" * 1000)
    (folder / "A" / ".hidden" / "6.flac").write_bytes(b"x" * 1000)
    return folder


async def _add_request(
    factory: async_sessionmaker[AsyncSession],
    request_id: str,
    tracks: list[tuple[Path, str, str | None]],
    status: str = "completed",
    providers: tuple[str | None, ...] = (),
) -> None:
    async with factory() as session:
        session.add(
            Request(
                id=request_id, telegram_user_id=1, source_type="library", status=status
            )
        )
        await session.flush()
        session.add_all(
            Track(
                request_id=request_id,
                title="T",
                file_path=str(path),
                lyrics_status=lyrics,
                lyrics_kind=kind,
                lyrics_provider=provider,
            )
            for (path, lyrics, kind), provider in zip_longest(tracks, providers)
        )
        await session.commit()


async def test_every_part(
    session_factory: async_sessionmaker[AsyncSession], music: Path
) -> None:
    one, two, three, four = (
        music / "A" / name for name in ("1.flac", "2.FLAC", "3.mp3", "4.opus")
    )
    await _add_request(
        session_factory,
        "r1",
        providers=("lrclib", "genius", "unknown", None, "lrclib"),
        tracks=[
            (one, "translated", "synced"),
            (two, "untranslated", "plain"),
            (three, "translated_low_quality", "plain"),
            (four, "instrumental", None),
            (music / "A" / "gone.flac", "translated", "synced"),
        ],
    )
    # a later request of the same files: one done, one not yet
    await _add_request(
        session_factory,
        "r2",
        [(two, "translated", "synced"), (one, "pending", None)],
        providers=("lrclib",),
    )

    statistics = LibraryStatistics(_Library(), session_factory, music)  # type: ignore[arg-type]
    stats = await statistics.read()
    assert await statistics.lyrics_coverage() == {
        "tracks": 4,
        "translated": 3,
        "synced": 2,
        "plain": 1,
        "instrumental": 1,
        "missing": 0,
        "providers": [{"name": "lrclib", "tracks": 2}],
    }

    assert (stats["artists"], stats["albums"], stats["tracks"]) == (2, 3, 30)
    assert stats["size_bytes"] == 124
    assert stats["lyrics"] == {
        "translated": 3,
        "synced": 2,
        "plain": 1,
        "instrumental": 1,
    }
    assert [genre["name"] for genre in stats["genres"]] == ["B", "F", "C", "D", "E"]


async def test_a_part_that_fails_leaves_the_others(
    session_factory: async_sessionmaker[AsyncSession], music: Path, tmp_path: Path
) -> None:
    library = _Library()
    library.down = True
    path = music / "A" / "1.flac"
    await _add_request(session_factory, "r1", [(path, "translated", "synced")])

    stats = await LibraryStatistics(library, session_factory, music).read()  # type: ignore[arg-type]
    assert stats["albums"] is stats["genres"] is None
    assert stats["size_bytes"] == 124

    # no folder of music: no size, the lyrics are counted from the rows alone
    library.down = False
    stats = await LibraryStatistics(library, session_factory, tmp_path / "no").read()  # type: ignore[arg-type]
    assert stats["size_bytes"] is None
    assert stats["lyrics"]["translated"] == 1
    assert stats["albums"] == 3


async def test_the_disk_is_read_again_after_a_request_or_an_hour(
    session_factory: async_sessionmaker[AsyncSession],
    music: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = 1000.0
    walks: list[float] = []

    def walk(folder: Path) -> dict[str, int]:
        walks.append(now)
        return audio_sizes(folder)

    monkeypatch.setattr(statistics, "audio_sizes", walk)
    stats = LibraryStatistics(
        _Library(),  # type: ignore[arg-type]
        session_factory,
        music,
        clock=lambda: now,
    )

    await stats.read()
    now = 1100.0
    await stats.read()
    assert walks == [1000.0]

    # an unfinished request changes nothing yet
    await _add_request(session_factory, "r1", [], status="importing")
    await stats.read()
    assert walks == [1000.0]
    await _add_request(session_factory, "r2", [])
    await stats.read()
    assert walks == [1000.0, 1100.0]

    # the next one finishes right after: not for every request of a scan
    await _add_request(session_factory, "r3", [])
    now = 1130.0
    await stats.read()
    assert walks == [1000.0, 1100.0]
    now = 1160.0
    await stats.read()
    assert walks == [1000.0, 1100.0, 1160.0]
    now = 1160.0 + statistics.FILES_TTL_SECONDS
    await stats.read()
    assert len(walks) == 4
