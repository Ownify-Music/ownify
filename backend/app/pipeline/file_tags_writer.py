"""Writing into an audio file without touching its other hard links.

An imported file may share its data with a copy elsewhere on the disk: the
import makes a hard link instead of copying. ``mutagen`` writes in place, so
a tag written into the library's file would change those other files too.
Every tag writer therefore opens the path :func:`writable` yields: the file
itself when it has a single link, otherwise a copy that takes its place once
the writing succeeded.
"""

from __future__ import annotations

import logging
import os
import shutil
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from app.core.journal import record

logger = logging.getLogger(__name__)

# part of the name of every temporary copy
TAG_COPY_MARK = ".ownify-tag"
# a copy older than this belongs to a process that no longer runs
_LEFTOVER_SECONDS = 3600.0


def is_tag_copy(name: str) -> bool:
    """Whether a file name is one of :func:`writable`'s temporary copies."""
    return name.startswith(".") and TAG_COPY_MARK in name


def hidden_copy_of(target: Path) -> Path:
    """Where a new version of ``target`` is written before it takes its place.

    The library server does not see the name, and the clean-up knows it.
    """
    return target.with_name(f".{target.stem}{TAG_COPY_MARK}{target.suffix}")


@contextmanager
def writable(path: str | Path) -> Iterator[str]:
    """Yield a path whose content only this library file has.

    Blocking (it may copy the whole file) — use it on a worker thread. When
    the block raises, the file stays as it was. The modification time of a
    replaced file is new, so a library server notices the change.
    """
    target = Path(path)
    if target.stat().st_nlink <= 1:
        yield str(target)
        record("file_written", what="tags", path=str(target))
        return
    copy = hidden_copy_of(target)
    try:
        _copy(target, copy)
        yield str(copy)
        sync_to_disk(copy)
        os.replace(copy, target)
    finally:
        with suppress(OSError):
            copy.unlink(missing_ok=True)
    record("file_written", what="tags", path=str(target))
    logger.info("tags written into a copy of the linked file %s", target.name)


def _copy(source: Path, copy: Path) -> None:
    shutil.copyfile(source, copy)
    take_mode_and_owner(source, copy)


def take_mode_and_owner(source: Path, copy: Path) -> None:
    """Let ``copy`` belong to whom ``source`` belongs."""
    shutil.copymode(source, copy)
    if hasattr(os, "chown"):
        owner = source.stat()
        with suppress(OSError):  # not our file: the copy is ours, still readable
            os.chown(copy, owner.st_uid, owner.st_gid)


def sync_to_disk(path: Path) -> None:
    """Get the copy on the disk before it replaces the original."""
    with open(path, "rb+") as file:
        os.fsync(file.fileno())


def remove_leftovers(folder: str | Path, names: list[str]) -> None:
    """Delete the copies among ``names`` that a killed process left behind."""
    for name in names:
        if not is_tag_copy(name):
            continue
        copy = Path(folder) / name
        with suppress(OSError):
            if time.time() - copy.stat().st_mtime > _LEFTOVER_SECONDS:
                copy.unlink()
                logger.info("removed an unfinished copy: %s", copy)
