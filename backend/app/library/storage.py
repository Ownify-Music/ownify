"""Where the space on the disk goes, and what of it can be had back.

The space is told by *areas*: the library, the backups, and what the modules
add (``add_storage_area``). An area is a name and its folders; a folder of
another area inside them counts there. A file with several hard links takes
its space once, so it is counted once: for the first area that has it.

An area may say after how long its files are of no more use. Only those files
are removed by the clean-up, and only from folders that cannot hold anything
else: never from the library or a folder above it, whatever a setting says.
From the library itself only the leftovers of interrupted work go.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import stat as stat_mode
import time
from collections import Counter
from collections.abc import Awaitable, Callable, Iterable, Iterator, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

from app.pipeline.file_tags_writer import is_tag_copy

logger = logging.getLogger(__name__)

GIB = 1024**3
READ_TTL_SECONDS = 600.0
# an interrupted piece of work is not taken up again after a day
LEFTOVER_SECONDS = 86_400.0
# a file set aside while a better one is on its way
SET_ASIDE_SUFFIX = ".ownify-held"

LIBRARY = "library"
BACKUPS = "backups"

# After how many seconds a file is of no more use; None: it is never removed
KeepSeconds = Callable[[], Awaitable[float | None]]


class CleanUpRunningError(Exception):
    """A clean-up is already under way."""


@dataclass(frozen=True)
class StorageArea:
    """A named part of the disk."""

    name: str
    folders: Sequence[Path]
    keep_seconds: KeepSeconds | None = None


@dataclass(frozen=True)
class Disk:
    """The disk the library is on."""

    total: int
    free: int


@dataclass
class _Area:
    """An area while the disk is read: real folders and what was found."""

    name: str
    folders: list[str]
    keep: float | None = None
    size: int = 0
    # file → [size, links there are, links that may go]
    disposable: dict[tuple[int, int], list[int]] = field(default_factory=dict)

    @property
    def cleanable(self) -> int:
        """What becomes free: files whose every link may go."""
        return sum(
            size for size, links, seen in self.disposable.values() if seen >= links
        )


def is_leftover(name: str) -> bool:
    """Whether a file of the library is a trace of interrupted work."""
    return (
        name.endswith(SET_ASIDE_SUFFIX)
        or is_tag_copy(name)
        or (name.startswith(".lyrics-") and name.endswith(".tmp"))
    )


class Storage:
    """The space the parts of Ownify take on the disk of the library."""

    def __init__(
        self,
        music_dir: Path,
        data_dir: Path,
        areas: Sequence[StorageArea] = (),
        *,
        warn_below_gb: float = 0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._music_dir = music_dir
        self._data_dir = data_dir
        self._areas = [StorageArea(LIBRARY, [music_dir]), *areas]
        self.warn_below = int(warn_below_gb * GIB)
        self._clock = clock
        self._lock = asyncio.Lock()
        self._cleaning = False
        self._known: list[_Area] | None = None
        self._read_at = 0.0

    def refresh(self) -> None:
        """Read the files again next time: something was deleted."""
        self._known = None

    def disk(self) -> Disk | None:
        """Total and free space now; ``None`` when it cannot be read."""
        try:
            usage = shutil.disk_usage(self._music_dir)
        except OSError as error:
            logger.warning("the space on the disk cannot be read: %s", error)
            return None
        return Disk(usage.total, usage.free)

    def is_low(self) -> bool:
        """Whether less is free than ``DISK_FREE_WARN_GB``."""
        disk = self.disk() if self.warn_below else None
        return disk is not None and disk.free < self.warn_below

    async def areas(self) -> list[dict[str, int | str]]:
        """Every area with its size and what a clean-up would free.

        The files are read at most once in ten minutes.
        """
        async with self._lock:
            age = self._clock() - self._read_at
            if self._known is None or age >= READ_TTL_SECONDS:
                areas = await self._prepared()
                await asyncio.to_thread(_measure, areas, time.time())
                self._known, self._read_at = areas, self._clock()
            return [
                {
                    "name": area.name,
                    "bytes": area.size,
                    "cleanable_bytes": area.cleanable,
                }
                for area in self._known
            ]

    async def clean_up(self) -> int:
        """Remove what is of no more use; how many bytes became free."""
        if self._cleaning:
            raise CleanUpRunningError
        self._cleaning = True
        try:
            areas = await self._prepared()
            freed = await asyncio.to_thread(_clean, areas, time.time())
        finally:
            self._cleaning = False
            self.refresh()
        logger.info("clean-up of the disk: %d bytes freed", freed)
        return freed

    async def _prepared(self) -> list[_Area]:
        """The areas with real paths and the ages their owners name now."""
        found = []
        for area in self._areas:
            folders = list(
                dict.fromkeys(os.path.realpath(path) for path in area.folders)
            )
            keep = None
            if area.name == LIBRARY:
                keep = LEFTOVER_SECONDS
            elif area.keep_seconds is not None and self._may_be_cleaned(area, folders):
                keep = await area.keep_seconds()
            found.append(_Area(area.name, folders, keep))
        return found

    def _may_be_cleaned(self, area: StorageArea, folders: Iterable[str]) -> bool:
        """Whether nothing but the area's own files can be in its folders."""
        music = os.path.realpath(self._music_dir)
        data = os.path.realpath(self._data_dir)
        kept = {
            os.path.realpath(path)
            for other in self._areas
            if other.keep_seconds is None
            for path in other.folders
        }
        for folder in folders:
            if (
                folder in kept
                or _within(folder, music)
                or _within(music, folder)
                or _within(data, folder)
            ):
                logger.warning(
                    "%s is never cleaned up: %s holds other files too",
                    area.name,
                    folder,
                )
                return False
        return True


def _within(path: str, folder: str) -> bool:
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def _files(root: str, others: set[str]) -> Iterator[tuple[str, os.stat_result]]:
    """The regular files under ``root``, without the folders of ``others``."""
    for folder, dirs, names in os.walk(root):
        dirs[:] = [name for name in dirs if os.path.join(folder, name) not in others]
        for name in names:
            path = os.path.join(folder, name)
            with suppress(OSError):  # it vanished meanwhile
                found = os.lstat(path)
                if stat_mode.S_ISREG(found.st_mode):
                    yield path, found


def _walk(areas: Sequence[_Area]) -> Iterator[tuple[_Area, str, str, os.stat_result]]:
    """Every file once: its area, the folder of the area, the path, its facts."""
    roots = {folder for area in areas for folder in area.folders}
    seen: set[str] = set()
    for area in areas:
        for root in area.folders:
            if root in seen:
                continue
            seen.add(root)
            for path, found in _files(root, roots - {root}):
                yield area, root, path, found


def _may_go(area: _Area, path: str, found: os.stat_result, now: float) -> bool:
    if area.keep is None:
        return False
    if area.name == LIBRARY and not is_leftover(os.path.basename(path)):
        return False
    # a rename or a new link changes only the time of the inode
    return now - max(found.st_mtime, found.st_ctime) > area.keep


def _measure(areas: Sequence[_Area], now: float) -> None:
    counted: set[tuple[int, int]] = set()
    for area, _, path, found in _walk(areas):
        file = (found.st_dev, found.st_ino)
        if file not in counted:
            counted.add(file)
            area.size += found.st_size
        if _may_go(area, path, found, now):
            entry = area.disposable.setdefault(file, [found.st_size, found.st_nlink, 0])
            entry[2] += 1


def _clean(areas: Sequence[_Area], now: float) -> int:
    freed = 0
    failed: Counter[str] = Counter()
    going = [entry for entry in _walk(areas) if _may_go(entry[0], *entry[2:], now)]
    for area, root, path, _ in going:
        try:
            found = os.lstat(path)
            if not _may_go(area, path, found, now):
                continue  # somebody took it up again
            os.unlink(path)
        except OSError:
            failed[area.name] += 1
            continue
        if found.st_nlink <= 1:
            freed += found.st_size
        _remove_empty(os.path.dirname(path), root)
    for name, count in failed.items():
        logger.warning("clean-up: %d files of %s could not be removed", count, name)
    return freed


def _remove_empty(folder: str, root: str) -> None:
    """The folders a removed file leaves empty, never ``root`` itself."""
    while folder != root and _within(folder, root):
        try:
            os.rmdir(folder)
        except OSError:
            return
        folder = os.path.dirname(folder)
