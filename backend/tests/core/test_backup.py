"""Unit tests for the BackupService (snapshot, archive, retention, scheduler)."""

from __future__ import annotations

import asyncio
import sqlite3
import tarfile
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.core.backup import BackupService

# an SQLite database enters the archive as one file of the data tree
_ENGINE = create_async_engine("sqlite+aiosqlite:///:memory:")
pytestmark = pytest.mark.sqlite


def _make_settings(tmp_path: Path, retention: int = 14) -> Settings:
    data_dir = tmp_path / "data"
    return Settings(
        DATA_DIR=str(data_dir),
        BACKUP_DIR=str(data_dir / "backups"),
        DATABASE_PATH=str(data_dir / "backend" / "ownify.db"),
        BACKUP_RETENTION_COUNT=retention,
        BACKUP_ENABLED="true",
        BACKUP_TIME_UTC="00:00",
    )


def _seed_data_tree(tmp_path: Path) -> Path:
    """Build a small data tree: backend DB + custom folders + exclusions."""
    data_dir = tmp_path / "data"
    backend = data_dir / "backend"
    backend.mkdir(parents=True)
    db_path = backend / "ownify.db"
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
        connection.executemany(
            "INSERT INTO items (name) VALUES (?)", [(f"row-{i}",) for i in range(3)]
        )
        connection.commit()
    finally:
        connection.close()
    # live WAL sidecars must never enter the archive
    (backend / "ownify.db-wal").write_bytes(b"wal")
    (backend / "ownify.db-shm").write_bytes(b"shm")
    # excluded bulk-data entries
    (data_dir / "cache" / "work").mkdir(parents=True)
    (data_dir / "cache" / "work" / "song.flac").write_bytes(b"x")
    (data_dir / "music" / "Artist").mkdir(parents=True)
    (data_dir / "music" / "Artist" / "album.flac").write_bytes(b"x")
    for name in ("import", "filebrowser"):
        (data_dir / name).mkdir()
        (data_dir / name / "album.flac").write_bytes(b"x")
    # a custom top-level folder that MUST be included
    (data_dir / "navidrome" / "config").mkdir(parents=True)
    (data_dir / "navidrome" / "config" / "navidrome.db").write_bytes(b"navidrome-db")
    return data_dir


def _member_names(archive: Path) -> set[str]:
    with tarfile.open(archive, "r:gz") as tar:
        return {member.name for member in tar.getmembers()}


@pytest.mark.asyncio
async def test_archive_exclusions_and_inclusions(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(
        _make_settings(tmp_path),
        engine=_ENGINE,
        excluded=["cache"],  # what an extension keeps out
    )

    result = await service.create_backup_now()

    assert result is not None
    assert result.is_file()
    names = _member_names(result)
    assert not any(name.startswith("cache/") for name in names)
    kept_out = {"music", "import", "filebrowser"}
    assert not kept_out & {name.split("/")[0] for name in names}
    assert not any(name.startswith("backups/") for name in names)
    assert any(name.startswith("navidrome/") for name in names)
    assert "navidrome/config/navidrome.db" in names


@pytest.mark.asyncio
async def test_an_archive_is_for_its_owner_only(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    archive = await service.create_backup_now()

    assert archive is not None
    assert archive.stat().st_mode & 0o777 == 0o600


@pytest.mark.asyncio
async def test_snapshot_is_valid_sqlite_without_sidecars(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    result = await service.create_backup_now()
    assert result is not None

    names = _member_names(result)
    assert "backend/ownify.db" in names
    assert "backend/ownify.db-wal" not in names
    assert "backend/ownify.db-shm" not in names

    with tarfile.open(result, "r:gz") as tar:
        extracted = tar.extractfile("backend/ownify.db")
        assert extracted is not None
        snapshot_bytes = extracted.read()

    snapshot_path = tmp_path / "snapshot.db"
    snapshot_path.write_bytes(snapshot_bytes)
    connection = sqlite3.connect(snapshot_path)
    try:
        count = connection.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    finally:
        connection.close()
    assert count == 3


@pytest.mark.asyncio
async def test_idempotent_same_day_returns_none(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    first = await service.create_backup_now()
    assert first is not None
    mtime = first.stat().st_mtime_ns

    second = await service.create_backup_now()

    assert second is None
    assert first.stat().st_mtime_ns == mtime
    assert not list(first.parent.glob("*.part"))
    assert not (first.parent / ".partial").exists()


@pytest.mark.asyncio
async def test_retention_keeps_newest_n(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    backup_dir = tmp_path / "data" / "backups"
    backup_dir.mkdir(parents=True)
    for day in range(1, 6):  # 5 old archives, retention = 3
        (backup_dir / f"ownify-backup-2024-01-{day:02d}.tar.gz").write_bytes(b"old")

    service = BackupService(_make_settings(tmp_path, retention=3), engine=_ENGINE)
    result = await service.create_backup_now()

    assert result is not None
    remaining = sorted(path.name for path in backup_dir.glob("*.tar.gz"))
    assert len(remaining) == 3
    assert "ownify-backup-2024-01-04.tar.gz" in remaining
    assert "ownify-backup-2024-01-05.tar.gz" in remaining
    assert "ownify-backup-2024-01-01.tar.gz" not in remaining


@pytest.mark.asyncio
async def test_retention_zero_deletes_nothing(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    backup_dir = tmp_path / "data" / "backups"
    backup_dir.mkdir(parents=True)
    for day in range(1, 4):
        (backup_dir / f"ownify-backup-2024-02-{day:02d}.tar.gz").write_bytes(b"old")

    service = BackupService(_make_settings(tmp_path, retention=0), engine=_ENGINE)
    await service.create_backup_now()

    remaining = sorted(path.name for path in backup_dir.glob("*.tar.gz"))
    assert len(remaining) == 4  # 3 old + today's new archive


@pytest.mark.asyncio
async def test_member_paths_mirror_data_tree(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    result = await service.create_backup_now()
    assert result is not None

    names = _member_names(result)
    assert any(name == "backend" or name.startswith("backend/") for name in names)
    assert any(name == "navidrome" or name.startswith("navidrome/") for name in names)
    assert not any(name.startswith("/") for name in names)


@pytest.mark.asyncio
async def test_missing_database_file_skips_snapshot(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    (data_dir / "navidrome").mkdir(parents=True)
    (data_dir / "navidrome" / "config.db").write_bytes(b"x")
    settings = Settings(
        DATA_DIR=str(data_dir),
        BACKUP_DIR=str(data_dir / "backups"),
        DATABASE_PATH=str(data_dir / "backend" / "ownify.db"),
        BACKUP_RETENTION_COUNT=14,
    )
    service = BackupService(settings, engine=_ENGINE)

    result = await service.create_backup_now()

    assert result is not None
    names = _member_names(result)
    assert "backend/ownify.db" not in names
    assert "navidrome/config.db" in names


# ─── Scheduler ────────────────────────────────────────────────────────────────


def _stop_after_first_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Patch asyncio.sleep to record the delay, then end the loop gracefully."""
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        raise asyncio.CancelledError

    monkeypatch.setattr("app.core.backup.asyncio.sleep", fake_sleep)
    return sleeps


@pytest.mark.asyncio
async def test_scheduler_catchup_creates_todays_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)
    sleeps = _stop_after_first_sleep(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()

    backup_dir = tmp_path / "data" / "backups"
    archives = list(backup_dir.glob("ownify-backup-*.tar.gz"))
    assert len(archives) == 1
    assert len(sleeps) == 1
    assert 0 < sleeps[0] <= 86400


@pytest.mark.asyncio
async def test_scheduler_existing_archive_no_new_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)
    first = await service.create_backup_now()
    assert first is not None
    mtime = first.stat().st_mtime_ns
    _stop_after_first_sleep(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()

    assert first.stat().st_mtime_ns == mtime
    assert len(list(first.parent.glob("ownify-backup-*.tar.gz"))) == 1


@pytest.mark.asyncio
async def test_scheduler_second_run_same_day_no_duplicate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)
    _stop_after_first_sleep(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()
    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()

    backup_dir = tmp_path / "data" / "backups"
    assert len(list(backup_dir.glob("ownify-backup-*.tar.gz"))) == 1


def test_seconds_until_next_around_midnight(tmp_path: Path) -> None:
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    now = datetime(2024, 6, 1, 23, 59, 30, tzinfo=UTC)
    assert service.seconds_until_next(now) == 30.0

    now = datetime(2024, 6, 1, 0, 0, 10, tzinfo=UTC)
    assert service.seconds_until_next(now) == pytest.approx(86390.0)

    now = datetime(2024, 6, 1, 12, 0, 0, tzinfo=UTC)
    assert service.seconds_until_next(now) == pytest.approx(43200.0)


def test_invalid_backup_time_falls_back_with_error(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    settings = _make_settings(tmp_path)
    settings = settings.model_copy(update={"backup_time_utc": "25:99"})
    service = BackupService(settings, engine=_ENGINE)

    with caplog.at_level("ERROR", logger="app.core.backup"):
        seconds = service.seconds_until_next(datetime(2024, 6, 1, 12, 0, 0, tzinfo=UTC))

    assert seconds == pytest.approx(43200.0)
    assert any("BACKUP_TIME_UTC" in record.message for record in caplog.records)


@pytest.mark.asyncio
async def test_scheduler_recovers_from_iteration_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)
    calls: list[int] = []

    async def flaky_backup() -> Path | None:
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("boom")
        raise asyncio.CancelledError

    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(service, "create_backup_now", flaky_backup)
    monkeypatch.setattr("app.core.backup.asyncio.sleep", fake_sleep)

    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()

    assert sleeps == [60.0]
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_disappearing_transient_file_does_not_fail_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_data_tree(tmp_path)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    transient = tmp_path / "data" / "navidrome" / "config" / "ghost.db-shm"
    transient.write_bytes(b"temp")

    original_open = open

    def flaky_open(file, *args, **kwargs):
        if str(file).endswith("ghost.db-shm"):
            raise FileNotFoundError(2, "No such file or directory", str(file))
        return original_open(file, *args, **kwargs)

    monkeypatch.setattr("builtins.open", flaky_open)

    result = await service.create_backup_now()
    assert result is not None
    assert result.is_file()


# ─── Third-party SQLite databases are snapshotted, not copied raw ────────────


def _wal_database_with_uncheckpointed_rows(path: Path) -> sqlite3.Connection:
    """A WAL database whose rows live only in the -wal file (open writer)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA wal_autocheckpoint=0")
    connection.execute("CREATE TABLE artists (name TEXT)")
    connection.executemany(
        "INSERT INTO artists VALUES (?)", [("Radiohead",), ("Portishead",)]
    )
    connection.commit()
    return connection


def _extract_rows(archive: Path, member: str, tmp_path: Path) -> list[str]:
    with tarfile.open(archive, "r:gz") as tar:
        extracted = tar.extractfile(member)
        assert extracted is not None
        copy = tmp_path / "extracted.db"
        copy.write_bytes(extracted.read())
    connection = sqlite3.connect(copy)
    try:
        return [row[0] for row in connection.execute("SELECT name FROM artists")]
    finally:
        connection.close()


@pytest.mark.asyncio
async def test_live_third_party_wal_database_is_snapshotted(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    db = tmp_path / "data" / "navidrome" / "navidrome.db"
    writer = _wal_database_with_uncheckpointed_rows(db)
    try:
        assert (db.parent / "navidrome.db-wal").stat().st_size > 0
        service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

        result = await service.create_backup_now()
    finally:
        writer.close()

    assert result is not None
    names = _member_names(result)
    assert "navidrome/navidrome.db" in names
    assert "navidrome/navidrome.db-wal" not in names
    assert "navidrome/navidrome.db-shm" not in names
    assert sorted(_extract_rows(result, "navidrome/navidrome.db", tmp_path)) == [
        "Portishead",
        "Radiohead",
    ]


@pytest.mark.asyncio
async def test_unrelated_file_with_a_sidecar_like_name_is_kept(tmp_path: Path) -> None:
    _seed_data_tree(tmp_path)
    (tmp_path / "data" / "navidrome" / "notes-wal").write_bytes(b"not a sidecar")
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    result = await service.create_backup_now()

    assert result is not None
    assert "navidrome/notes-wal" in _member_names(result)


@pytest.mark.asyncio
async def test_snapshot_failure_falls_back_to_a_raw_copy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _seed_data_tree(tmp_path)
    db = tmp_path / "data" / "navidrome" / "navidrome.db"
    _wal_database_with_uncheckpointed_rows(db).close()

    def _locked(source: Path, target: Path) -> None:
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr("app.core.backup.snapshot_sqlite", _locked)
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)

    result = await service.create_backup_now()

    assert result is not None
    assert "navidrome/navidrome.db" in _member_names(result)
    assert "could not snapshot navidrome/navidrome.db" in caplog.text


def test_retry_delay_backs_off_exponentially_to_one_hour() -> None:
    from app.core.backup import retry_delay

    assert [retry_delay(n) for n in (1, 2, 3, 4, 5, 6, 7, 10)] == [
        60.0,
        120.0,
        240.0,
        480.0,
        960.0,
        1920.0,
        3600.0,
        3600.0,
    ]


@pytest.mark.asyncio
async def test_scheduler_backs_off_on_repeated_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = BackupService(_make_settings(tmp_path), engine=_ENGINE)
    calls: list[int] = []

    async def failing_backup() -> Path | None:
        calls.append(1)
        if len(calls) > 3:
            raise asyncio.CancelledError
        raise OSError("No space left on device")

    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(service, "create_backup_now", failing_backup)
    monkeypatch.setattr("app.core.backup.asyncio.sleep", fake_sleep)

    with pytest.raises(asyncio.CancelledError):
        await service.run_scheduler()

    assert sleeps == [60.0, 120.0, 240.0]
