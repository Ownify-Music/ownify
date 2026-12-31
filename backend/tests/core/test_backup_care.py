"""The archives after they are made: tried out, and copied away."""

from __future__ import annotations

import io
import json
import sqlite3
import tarfile
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings
from app.core.backup import DATABASE_ARCNAME, BackupService, is_archive_name
from app.core.backup_care import BackupCare
from app.core.backup_test import UnreadableArchiveError
from app.core.backup_test import test_archive as read_archive
from app.core.offsite import OffsiteCopies, OffsiteError
from app.db.models import Base

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)


def _name(day: int) -> str:
    return f"ownify-backup-2026-12-{day:02}.tar.gz"


def _database(path: Path, rows: int = 2000) -> bytes:
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    connection.executemany(
        "INSERT INTO items (name) VALUES (?)", [(f"row {i}" * 9,) for i in range(rows)]
    )
    connection.execute("CREATE INDEX by_name ON items (name)")
    connection.commit()
    connection.close()
    content = path.read_bytes()
    path.unlink()
    return content


def _archive(path: Path, files: dict[str, bytes]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "w:gz") as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return path


# ─── Whether an archive can be put back ──────────────────────────────────────


def test_a_good_archive_is_read_and_leaves_nothing_behind(tmp_path: Path) -> None:
    good = _database(tmp_path / "x.db")
    archive = _archive(
        tmp_path / "backups" / _name(1),
        {"backend/ownify.db": good, "navidrome/navidrome.db": good, "a.txt": b"text"},
    )
    assert read_archive(archive, DATABASE_ARCNAME) == 2
    assert [path.name for path in archive.parent.iterdir()] == [_name(1)]


def test_a_damaged_archive_is_noticed(tmp_path: Path) -> None:
    good = _database(tmp_path / "x.db")
    folder = tmp_path / "backups"
    broken = bytearray(good)
    broken[4096 * 3 : 4096 * 6] = b"\x07" * (4096 * 3)
    damaged = {
        "a page of the database": _archive(
            folder / _name(1), {"backend/ownify.db": bytes(broken)}
        ),
        "no database": _archive(folder / _name(2), {"a.txt": b"text"}),
    }
    cut = _archive(folder / _name(3), {"backend/ownify.db": good})
    cut.write_bytes(cut.read_bytes()[: cut.stat().st_size // 2])
    damaged["the end is missing"] = cut
    for what, archive in damaged.items():
        with pytest.raises(UnreadableArchiveError):
            read_archive(archive, DATABASE_ARCNAME)
        assert not (folder / ".restore-test").exists(), what


# ─── rclone ──────────────────────────────────────────────────────────────────


class _Rclone:
    """Answers like ``rclone rcd``; ``files`` = what is on the remote."""

    def __init__(self) -> None:
        self.files: dict[str, int] = {}
        self.sizes: dict[str, int] = {}
        self.running: list[str] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.broken: str | None = None
        self.down = False
        self._polls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("refused")
        assert request.headers["Authorization"].startswith("Basic ")
        method = request.url.path.lstrip("/")
        body = json.loads(request.content)
        self.calls.append((method, body))
        if method == self.broken:
            return httpx.Response(500, json={"error": "directory not found"})
        return httpx.Response(200, json=self._answer(method, body))

    def _answer(self, method: str, body: dict[str, Any]) -> dict[str, Any]:
        if method == "operations/list":
            return {"list": [{"Name": n, "Size": s} for n, s in self.files.items()]}
        if method == "core/stats":
            return {"transferring": [{"name": name} for name in self.running]}
        if method == "operations/copyfile":
            assert (body["srcFs"], body["_async"]) == ("/archives", True)
            self.files[body["dstRemote"]] = self.sizes[body["srcRemote"]]
            return {"jobid": 7}
        if method == "job/status":
            self._polls += 1
            done = self._polls % 2 == 0
            failed = self.broken == "copy"
            return {"finished": done, "success": not failed, "error": "quota"}
        if method == "operations/deletefile":
            del self.files[body["remote"]]
        return {}

    def did(self, method: str) -> list[str]:
        return [
            body.get("remote") or body.get("srcRemote", "")
            for name, body in self.calls
            if name == method
        ]


def _copies(rclone: _Rclone, keep: int = 3) -> OffsiteCopies:
    async def no_sleep(_: float) -> None:
        return None

    return OffsiteCopies(
        Settings(
            offsite_remote="secret:ownify",
            offsite_password="x",
            offsite_retention_count=keep,
        ),
        httpx.AsyncClient(transport=httpx.MockTransport(rclone)),
        sleep=no_sleep,
    )


def _here(tmp_path: Path, rclone: _Rclone, *days: int) -> list[Path]:
    """Archives of these days, the newest first."""
    found = []
    for day in sorted(days, reverse=True):
        path = tmp_path / _name(day)
        path.write_bytes(b"x" * day)
        rclone.sizes[path.name] = day
        found.append(path)
    return found


async def test_only_what_is_missing_is_copied_the_newest_first(tmp_path: Path) -> None:
    rclone = _Rclone()
    archives = _here(tmp_path, rclone, 1, 2, 3, 4, 5)
    # day 4 was cut short
    rclone.files = {_name(3): 3, _name(4): 1, "photo.jpg": 9}
    assert await _copies(rclone).sync(archives) == [_name(5), _name(4)]
    assert rclone.files == {
        _name(3): 3,
        _name(4): 4,
        _name(5): 5,
        "photo.jpg": 9,
    }


async def test_old_copies_go_and_foreign_files_stay(tmp_path: Path) -> None:
    rclone = _Rclone()
    foreign = {"ownify-backup-old.tar.gz": 1, "ownify-backup-2026-12-01.tar.gz.txt": 1}
    rclone.files = {_name(1): 1, _name(2): 2, _name(3): 3, **foreign}
    await _copies(rclone).sync(_here(tmp_path, rclone, 4))
    assert set(rclone.files) == {_name(2), _name(3), _name(4), *foreign}
    # everything is kept with 0
    rclone.files = {_name(day): day for day in range(1, 9)}
    await _copies(rclone, keep=0).sync([])
    assert len(rclone.files) == 8


async def test_a_copy_that_still_runs_is_not_started_again(tmp_path: Path) -> None:
    rclone = _Rclone()
    rclone.running = [_name(5)]
    assert await _copies(rclone).sync(_here(tmp_path, rclone, 5)) == []


@pytest.mark.parametrize("broken", ["operations/list", "copy", "operations/mkdir"])
async def test_nothing_is_deleted_after_a_failure(tmp_path: Path, broken: str) -> None:
    rclone = _Rclone()
    rclone.files = {_name(day): day for day in (1, 2, 3)}
    rclone.broken = broken
    with pytest.raises(OffsiteError, match=r"quota|directory not found"):
        await _copies(rclone).sync(_here(tmp_path, rclone, 9))
    assert rclone.did("operations/deletefile") == []


def test_the_names_of_the_archives() -> None:
    assert is_archive_name(_name(1))
    assert not is_archive_name("ownify-backup-2026-12-01.tar.gz.part")
    assert not is_archive_name("../ownify-backup-2026-12-01.tar.gz")


# ─── Both, every hour ────────────────────────────────────────────────────────


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'care.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def test_the_newest_archive_is_tried_once_a_week(tmp_path: Path, factory) -> None:
    folder = tmp_path / "data" / "backups"
    settings = Settings(
        data_dir=str(tmp_path / "data"), backup_dir=str(folder), backup_test_days=7
    )
    good = _database(tmp_path / "x.db")
    now = [NOW]
    backups = BackupService(settings, engine=create_async_engine("sqlite+aiosqlite://"))
    care = BackupCare(
        settings, backups, _copies(_Rclone()), factory, clock=lambda: now[0]
    )
    await care.test_newest()  # nothing is there yet
    assert not await care.last_test_failed()

    bad = _archive(folder / _name(1), {"a.txt": b"text"})
    await care.test_newest()
    assert await care.last_test_failed()
    # the same one is not read every hour, the next one is read at once
    _archive(bad, {"backend/ownify.db": good})
    await care.test_newest()
    assert await care.last_test_failed()
    _archive(folder / _name(2), {"backend/ownify.db": good})
    await care.test_newest()
    assert not await care.last_test_failed()

    # after a good one there is a week of rest
    _archive(folder / _name(3), {"a.txt": b"text"})
    now[0] += timedelta(days=6)
    await care.test_newest()
    assert not await care.last_test_failed()
    now[0] += timedelta(days=1)
    await care.test_newest()
    assert await care.last_test_failed()


async def test_how_the_copying_went_is_remembered(tmp_path: Path, factory) -> None:
    folder = tmp_path / "data" / "backups"
    settings = Settings(data_dir=str(tmp_path / "data"), backup_dir=str(folder))
    rclone = _Rclone()
    folder.mkdir(parents=True)
    _here(folder, rclone, 4)
    backups = BackupService(settings, engine=create_async_engine("sqlite+aiosqlite://"))
    care = BackupCare(settings, backups, _copies(rclone), factory)
    assert await care.offsite_problem() is None
    rclone.down = True
    await care.copy_offsite()
    assert await care.offsite_problem() == "offsite_no_answer"
    rclone.down, rclone.broken = False, "copy"
    await care.copy_offsite()
    assert await care.offsite_problem() == "offsite_failed"
    rclone.broken, rclone.files = None, {}
    await care.copy_offsite()
    assert await care.offsite_problem() is None
    assert list(rclone.files) == [_name(4)]
