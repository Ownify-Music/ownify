"""Whether an archive of the backup can be put back.

The whole archive is read, and every database in it is unpacked beside it and
checked by SQLite itself. Nothing of the running server is touched.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import tarfile
from pathlib import Path

logger = logging.getLogger(__name__)

_FOLDER = ".restore-test"
_MAGIC = b"SQLite format 3\x00"
_CHUNK = 1024 * 1024


class UnreadableArchiveError(Exception):
    """The archive is damaged, or a database in it is."""


def test_archive(archive: Path, database: str) -> int:
    """How many databases were checked; ``database`` must be among them.

    Blocking (it reads all of it) — use it on a worker thread.

    Raises:
        UnreadableArchiveError: it could not be put back.
    """
    work = archive.parent / _FOLDER
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    names: set[str] = set()
    try:
        with tarfile.open(archive, "r|gz") as tar:
            for member in tar:
                if member.isfile():
                    _read(tar, member, work / "database", names)
    except (tarfile.TarError, EOFError, OSError, sqlite3.Error) as error:
        raise UnreadableArchiveError(f"{archive.name}: {error}") from error
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if database not in names:
        raise UnreadableArchiveError(f"{archive.name}: there is no {database} in it")
    return len(names)


# pytest would take it for a test
test_archive.__test__ = False  # type: ignore[attr-defined]


def _read(
    tar: tarfile.TarFile, member: tarfile.TarInfo, copy: Path, names: set[str]
) -> None:
    """Read one file; a database is written to ``copy`` and checked."""
    source = tar.extractfile(member)
    if source is None:
        return
    head = source.read(_CHUNK)
    if not head.startswith(_MAGIC):
        while source.read(_CHUNK):
            pass
        return
    with open(copy, "wb") as target:
        target.write(head)
        shutil.copyfileobj(source, target, _CHUNK)
    _check(copy, member.name)
    names.add(member.name)
    copy.unlink()


def _check(path: Path, name: str) -> None:
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?immutable=1", uri=True)
    try:
        answer = connection.execute("PRAGMA integrity_check(1)").fetchone()
    finally:
        connection.close()
    if answer is None or answer[0] != "ok":
        raise UnreadableArchiveError(f"{name}: {answer and answer[0]}")
