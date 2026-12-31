"""The space on the disk: what is counted, what may go, and the warning."""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.notification_contract import check_payload

from app.db.base import Base
from app.library import storage as storage_module
from app.library.disk_watch import DiskWatch
from app.library.storage import (
    GIB,
    CleanUpRunningError,
    Disk,
    Storage,
    StorageArea,
    is_leftover,
)

DAY = 86_400.0


def _file(path: Path, size: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


async def _day() -> float:
    return DAY


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch) -> None:
    """Look two days from now: every file here is old."""
    real = time.time
    monkeypatch.setattr(storage_module.time, "time", lambda: real() + 2 * DAY)


def _storage(root: Path, *areas: StorageArea, **options: Any) -> Storage:
    (root / "music").mkdir(exist_ok=True)
    return Storage(root / "music", root, areas, **options)


def _work(root: Path) -> StorageArea:
    return StorageArea("work", [root / "in/a", root / "in/a/part"], _day)


async def _sizes(storage: Storage) -> dict[str, tuple[Any, Any]]:
    return {
        str(area["name"]): (area["bytes"], area["cleanable_bytes"])
        for area in await storage.areas()
    }


async def test_a_linked_file_counts_once_for_the_first_area(tmp_path: Path) -> None:
    song = _file(tmp_path / "music/A/1.flac", 100)
    _file(tmp_path / "in/2.flac", 30)
    os.link(song, tmp_path / "in/1.flac")
    _file(tmp_path / "in/a/3.flac", 7)
    _file(tmp_path / "in/a/part/4.flac", 5)
    storage = _storage(
        tmp_path, StorageArea("kept", [tmp_path / "in"]), _work(tmp_path)
    )
    # the folders of one area inside another count for their own
    assert await _sizes(storage) == {
        "library": (100, 0),
        "kept": (30, 0),
        "work": (12, 0),
    }


@pytest.mark.usefixtures("later")
async def test_only_what_really_becomes_free_is_promised_and_told(
    tmp_path: Path,
) -> None:
    song = _file(tmp_path / "music/A/1.flac", 100)
    _file(tmp_path / "in/a/job/x.flac", 0).unlink()
    os.link(song, tmp_path / "in/a/job/1.flac")
    twin = _file(tmp_path / "in/a/2.flac", 40)
    (tmp_path / "in/a/part").mkdir()
    os.link(twin, tmp_path / "in/a/part/2.flac")
    storage = _storage(tmp_path, _work(tmp_path))
    assert (await _sizes(storage))["work"] == (40, 40)

    assert await storage.clean_up() == 40
    assert song.stat().st_nlink == 1
    # the folder a file left empty goes, the area's own folders stay
    assert sorted(p.name for p in (tmp_path / "in/a").rglob("*")) == ["part"]
    # and the sizes are read again
    assert (await _sizes(storage))["work"] == (0, 0)


async def test_young_files_and_areas_without_an_age_stay(tmp_path: Path) -> None:
    young = _file(tmp_path / "in/a/2.flac", 40)
    # an old time of the content says nothing: it may come from the source
    os.utime(young, (1, 1))
    storage = _storage(tmp_path, _work(tmp_path))
    assert await storage.clean_up() == 0
    assert young.exists()


@pytest.mark.usefixtures("later")
async def test_of_the_library_only_leftovers_go(tmp_path: Path) -> None:
    kept = [_file(tmp_path / "music/A" / name, 10) for name in ("1.flac", "1.lrc")]
    for name in ("2.flac.ownify-held", ".lyrics-ab.tmp", ".1.ownify-tag.flac"):
        assert is_leftover(name)
        _file(tmp_path / "music/A" / name, 3)
    storage = _storage(tmp_path)
    assert await _sizes(storage) == {"library": (29, 9)}
    assert await storage.clean_up() == 9
    assert sorted((tmp_path / "music/A").iterdir()) == sorted(kept)


@pytest.mark.usefixtures("later")
@pytest.mark.parametrize("folder", ["", "music", "music/A", "kept"])
async def test_a_wrong_folder_is_never_cleaned(tmp_path: Path, folder: str) -> None:
    files = [
        _file(tmp_path / name, 5)
        for name in ("music/A/1.flac", "kept/2.flac", "ownify.db")
    ]
    storage = _storage(
        tmp_path,
        StorageArea("kept", [tmp_path / "kept"]),
        StorageArea("work", [tmp_path / folder], _day),
    )
    assert await storage.clean_up() == 0
    assert all(path.exists() for path in files)


@pytest.mark.usefixtures("later")
async def test_links_to_other_places_are_not_followed(tmp_path: Path) -> None:
    outside = _file(tmp_path / "other/1.txt", 5)
    (tmp_path / "in/a").mkdir(parents=True)
    (tmp_path / "in/a/link").symlink_to(tmp_path / "other", target_is_directory=True)
    storage = _storage(tmp_path, _work(tmp_path))
    assert (await _sizes(storage))["work"] == (0, 0)
    await storage.clean_up()
    assert outside.exists()


async def test_the_files_are_read_at_most_every_ten_minutes(tmp_path: Path) -> None:
    now = [0.0]
    storage = _storage(tmp_path, clock=lambda: now[0])
    await storage.areas()
    _file(tmp_path / "music/1.flac", 10)
    assert await _sizes(storage) == {"library": (0, 0)}
    now[0] = 601
    assert await _sizes(storage) == {"library": (10, 0)}


async def test_one_clean_up_at_a_time(tmp_path: Path) -> None:
    storage: Storage

    async def again() -> float:
        with pytest.raises(CleanUpRunningError):
            await storage.clean_up()
        return DAY

    storage = _storage(tmp_path, StorageArea("work", [tmp_path / "in"], again))
    await storage.clean_up()
    await storage.clean_up()  # and the next one may run


def test_a_disk_that_cannot_be_read_is_not_low(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "gone/x", tmp_path, warn_below_gb=1)
    if storage.disk() is None:
        assert storage.is_low() is False


class _Notifier:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.down = False

    async def notify(self, **envelope: Any) -> bool:
        if self.down:
            return False
        check_payload(envelope["notification_type"], envelope["payload"])
        self.sent.append(envelope)
        return True


async def test_the_owner_is_told_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    free = [20.0]
    monkeypatch.setattr(
        shutil, "disk_usage", lambda _: Disk(100 * GIB, int(free[0] * GIB))
    )
    notifier = _Notifier()

    def watch() -> DiskWatch:
        storage = Storage(tmp_path, tmp_path, warn_below_gb=10)
        return DiskWatch(storage, sessions, notifier, 7)  # type: ignore[arg-type]

    async def looks(*values: float) -> int:
        for value in values:
            free[0] = value
            await watch().check()  # every look after a restart
        return len(notifier.sent)

    notifier.down = True
    assert await looks(20, 9) == 0
    notifier.down = False
    assert await looks(9) == 1  # the bot was away: told now
    assert notifier.sent[0]["telegram_user_id"] == 7
    assert notifier.sent[0]["payload"]["free_bytes"] == 9 * GIB
    # around the limit nothing more is said; after real room, once again
    assert await looks(8, 11, 9) == 1
    assert await looks(12, 9, 9) == 2
    await engine.dispose()


def test_the_watch_needs_a_limit_and_an_owner(tmp_path: Path) -> None:
    for limit, owner, enabled in ((0, 7, False), (1, None, False), (1, 7, True)):
        storage = Storage(tmp_path, tmp_path, warn_below_gb=limit)
        watch = DiskWatch(storage, None, None, owner)  # type: ignore[arg-type]
        assert watch.enabled is enabled
