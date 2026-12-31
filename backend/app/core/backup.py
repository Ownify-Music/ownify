"""BackupService — daily tar.gz archive of the data tree.

Every SQLite database in the data tree — Ownify's own ``ownify.db`` and the
third-party ones (Navidrome's ``navidrome.db``, …) — enters the archive as a consistent snapshot taken
with SQLite's online backup API, never as a raw copy of a file another
process is writing. The ``-wal`` / ``-shm`` / ``-journal`` sidecars of a
snapshotted database are left out (the snapshot already contains their
committed content). A database that cannot be snapshotted (locked for too
long, unreadable) is copied as-is and logged at WARNING — best effort, the
rest of the archive still completes.

A database on a PostgreSQL server enters the archive as an SQLite file too,
under the name the file of ``DATABASE_PATH`` has by default
(``backend/ownify.db``): it can be put back into either (``app.db.copy_database``).

A failed run is retried with exponential backoff (60 s doubling to one
hour), so a full disk does not trigger a full snapshot + tar every minute.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import sqlite3
import tarfile
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tarfile import TarInfo

from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings
from app.core.audit_log import is_audit_file
from app.db.address import sqlite_address
from app.db.copy_database import copy_database

logger = logging.getLogger(__name__)

# bulk data that is not configuration (the library, the files waiting to be
# imported and what their file manager keeps, the archives), and the keys of the storage the archives are copied to
_BACKUP_EXCLUDED_NAMES = frozenset(
    {"music", "import", "filebrowser", "backups", "rclone"}
)
_SIDECAR_SUFFIXES = ("-wal", "-shm", "-journal")
_SQLITE_SUFFIXES = (".db", ".sqlite", ".sqlite3")
_SQLITE_MAGIC = b"SQLite format 3\x00"
_WORK_DIRNAME = ".partial"
# where the copy of a PostgreSQL database stands in the archive
DATABASE_ARCNAME = "backend/ownify.db"
_ARCHIVE_PREFIX = "ownify-backup-"
_ARCHIVE_SUFFIX = ".tar.gz"
_PART_SUFFIX = ".part"

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_ARCHIVE_NAME_RE = re.compile(r"ownify-backup-\d{4}-\d{2}-\d{2}\.tar\.gz")
_ERROR_RETRY_SECONDS = 60.0
_ERROR_RETRY_MAX_SECONDS = 3600.0
_SNAPSHOT_BUSY_TIMEOUT = 60.0


def _parse_backup_time(value: str) -> tuple[int, int]:
    """Parse ``HH:MM`` strictly; an invalid value falls back to ``00:00``."""
    match = _TIME_RE.match(value.strip())
    if match is None:
        logger.error(
            "invalid BACKUP_TIME_UTC=%r (expected HH:MM) — falling back to 00:00",
            value,
        )
        return (0, 0)
    return (int(match.group(1)), int(match.group(2)))


def is_archive_name(name: str) -> bool:
    """Whether a file is one of this service's archives, by its name."""
    return bool(_ARCHIVE_NAME_RE.fullmatch(name))


def retry_delay(consecutive_failures: int) -> float:
    """Backoff after ``consecutive_failures`` failed runs: 60 s doubling to 1 h."""
    exponent = max(consecutive_failures - 1, 0)
    return min(_ERROR_RETRY_SECONDS * (2**exponent), _ERROR_RETRY_MAX_SECONDS)


def is_sqlite_database(path: Path) -> bool:
    """Whether ``path`` is a SQLite database file (suffix + header magic)."""
    if not path.name.endswith(_SQLITE_SUFFIXES):
        return False
    try:
        with open(path, "rb") as handle:
            return handle.read(len(_SQLITE_MAGIC)) == _SQLITE_MAGIC
    except OSError:
        return False


def is_sidecar(path: Path) -> bool:
    """Whether ``path`` is the journal / WAL / shm file of a database beside it."""
    for suffix in _SIDECAR_SUFFIXES:
        if path.name.endswith(suffix):
            return path.with_name(path.name[: -len(suffix)]).is_file()
    return False


def snapshot_sqlite(source: Path, target: Path) -> None:
    """Copy a live SQLite database consistently via the online backup API.

    The source is opened read-only; readers never block a WAL writer, and a
    rollback-journal writer is waited for up to ``_SNAPSHOT_BUSY_TIMEOUT``.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    source_uri = f"{source.resolve().as_uri()}?mode=ro"
    src = sqlite3.connect(source_uri, uri=True, timeout=_SNAPSHOT_BUSY_TIMEOUT)
    try:
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()


class _ArchiveWriter:
    """Walk the data tree into a tar archive, snapshotting SQLite databases."""

    def __init__(
        self, tar: tarfile.TarFile, work: Path, left_out: frozenset[str] = frozenset()
    ) -> None:
        self._tar = tar
        self._work = work
        self._left_out = left_out

    def add(self, path: Path, arcname: str) -> None:
        """Add a file or directory tree; vanished or unreadable entries are skipped."""
        if arcname in self._left_out:
            return
        try:
            tarinfo = self._tar.gettarinfo(str(path), arcname=arcname)
        except (FileNotFoundError, PermissionError):
            return
        if tarinfo is None:
            return
        if tarinfo.isdir():
            self._add_dir(path, arcname, tarinfo)
        elif tarinfo.isreg():
            self._add_file(path, arcname, tarinfo)
        else:
            self._safe_addfile(tarinfo)

    def _add_dir(self, path: Path, arcname: str, tarinfo: TarInfo) -> None:
        try:
            self._tar.addfile(tarinfo)
            children = sorted(path.iterdir(), key=lambda p: p.name)
        except (FileNotFoundError, PermissionError):
            return
        for child in children:
            self.add(child, f"{arcname}/{child.name}")

    def _add_file(self, path: Path, arcname: str, tarinfo: TarInfo) -> None:
        if is_sidecar(path):
            return
        if is_sqlite_database(path):
            snapshot = self._snapshot(path, arcname)
            if snapshot is not None:
                # The snapshot is added directly (never re-walked: it is a
                # database file too) under the original archive name.
                self._add_raw(snapshot, self._tar.gettarinfo(str(snapshot), arcname))
                return
        self._add_raw(path, tarinfo)

    def _add_raw(self, path: Path, tarinfo: TarInfo) -> None:
        try:
            with open(path, "rb") as handle:
                self._tar.addfile(tarinfo, handle)
        except (FileNotFoundError, PermissionError):
            return

    def _snapshot(self, path: Path, arcname: str) -> Path | None:
        """Snapshot one database into work; ``None`` → fall back to a raw copy."""
        target = self._work / "snapshots" / arcname
        try:
            snapshot_sqlite(path, target)
        except (sqlite3.Error, OSError) as error:
            logger.warning(
                "backup: could not snapshot %s (%s) — copying the file as-is",
                arcname,
                error,
            )
            return None
        return target

    def _safe_addfile(self, tarinfo: TarInfo) -> None:
        try:
            self._tar.addfile(tarinfo)
        except (FileNotFoundError, PermissionError):
            return


class BackupService:
    """Archive the data tree once per UTC day with consistent DB snapshots."""

    def __init__(
        self,
        settings: Settings,
        engine: AsyncEngine,
        excluded: Iterable[str] = (),
        locations: Iterable[Path | str] = (),
    ) -> None:
        self._settings = settings
        self._engine = engine
        # top-level data folders the extensions keep out of the archive
        self._excluded = frozenset(excluded)
        # version locations of the installed extensions, for a database copy
        self._locations = list(locations)

    @property
    def _data_dir(self) -> Path:
        return Path(self._settings.data_dir)

    @property
    def _backup_dir(self) -> Path:
        return Path(self._settings.backup_dir)

    def _final_path(self, date: str) -> Path:
        return self._backup_dir / f"{_ARCHIVE_PREFIX}{date}{_ARCHIVE_SUFFIX}"

    def newest(self) -> Path | None:
        """The last archive that was made."""
        return next(iter(self.archives()), None)

    def archives(self) -> list[Path]:
        """Every archive, the newest first."""
        return sorted(
            self._backup_dir.glob(f"{_ARCHIVE_PREFIX}*{_ARCHIVE_SUFFIX}"),
            key=lambda path: path.name,
            reverse=True,
        )

    def seconds_until_next(self, now: datetime | None = None) -> float:
        """Seconds from ``now`` (UTC) until the next ``BACKUP_TIME_UTC``."""
        now = now or datetime.now(UTC)
        hour, minute = _parse_backup_time(self._settings.backup_time_utc)
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return (target - now).total_seconds()

    async def create_backup_now(self) -> Path | None:
        """Create today's archive; return ``None`` when it already exists."""
        date = datetime.now(UTC).strftime("%Y-%m-%d")
        final = self._final_path(date)
        if final.exists():
            logger.info("backup for %s already exists — skipping", date)
            return None
        if not self._data_dir.is_dir():
            logger.error("data dir %s does not exist — backup aborted", self._data_dir)
            return None

        work = self._backup_dir / _WORK_DIRNAME
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True, exist_ok=True)
        part = work / f"{_ARCHIVE_PREFIX}{date}{_ARCHIVE_SUFFIX}{_PART_SUFFIX}"

        try:
            await asyncio.to_thread(self._build_archive, part, work)
            os.replace(part, final)
        finally:
            shutil.rmtree(work, ignore_errors=True)

        self._prune()

        entry_count = await asyncio.to_thread(self._count_archive_members, final)
        logger.info(
            "backup published: %s (%d bytes, %d entries)",
            final,
            final.stat().st_size,
            entry_count,
        )
        return final

    async def run_scheduler(self) -> None:
        """Daily loop: startup catch-up, sleep until ``BACKUP_TIME_UTC``, run.

        The catch-up call self-checks today's archive, so restarts never
        duplicate the daily backup. Each iteration is wrapped so the loop
        never kills the process; a failed iteration is retried after
        :func:`retry_delay` (exponential backoff, reset by a success).
        ``CancelledError`` is re-raised for the TaskManager's graceful
        shutdown.
        """
        failures = 0
        while True:
            try:
                await self.create_backup_now()
            except asyncio.CancelledError:
                raise
            except Exception:
                failures += 1
                delay = retry_delay(failures)
                logger.exception(
                    "backup scheduler iteration failed (%d in a row) — retrying "
                    "in %.0f s",
                    failures,
                    delay,
                )
                await asyncio.sleep(delay)
                continue
            failures = 0
            seconds = self.seconds_until_next()
            logger.info(
                "backup scheduler: next run in %.0f s (BACKUP_TIME_UTC=%s)",
                seconds,
                self._settings.backup_time_utc,
            )
            await asyncio.sleep(seconds)

    def _build_archive(self, part: Path, work: Path) -> None:
        """Tar the top-level data entries (minus exclusions) into ``part``."""
        excluded = _BACKUP_EXCLUDED_NAMES | self._excluded | {self._backup_dir.name}
        database = self._copy_server_database(work)
        # a file from before the move to the server is no longer the database
        left_out = frozenset({DATABASE_ARCNAME} if database else ())
        # it holds the keys and the accounts of every service: its owner only
        descriptor = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with (
            os.fdopen(descriptor, "wb") as target,
            tarfile.open(fileobj=target, mode="w:gz") as tar,
        ):
            writer = _ArchiveWriter(tar, work, left_out)
            for entry in sorted(self._data_dir.iterdir(), key=lambda p: p.name):
                if entry.name in excluded or is_audit_file(entry.name):
                    continue
                writer.add(entry, arcname=entry.name)
            if database is not None:
                tar.add(database, arcname=DATABASE_ARCNAME)

    def _copy_server_database(self, work: Path) -> Path | None:
        """The PostgreSQL database as a file; ``None`` for an SQLite one.

        A copy that fails fails the backup: an archive without the database
        would look complete.
        """
        if self._engine.dialect.name != "postgresql":
            return None
        target = work / "ownify.db"
        copy_database(self._engine.url, sqlite_address(str(target)), self._locations)
        return target

    def _count_archive_members(self, archive_path: Path) -> int:
        """Safely count members in a finalized tar.gz archive."""
        with tarfile.open(archive_path, "r:gz") as tar:
            return len(tar.getmembers())

    def _prune(self) -> None:
        """Delete archives beyond ``BACKUP_RETENTION_COUNT`` (0 = unlimited)."""
        keep = self._settings.backup_retention_count
        if keep <= 0:
            return
        for stale in self.archives()[keep:]:
            logger.info("pruning old backup archive: %s", stale.name)
            stale.unlink(missing_ok=True)
