"""Deleting albums and tracks from the library.

What can be deleted is a file a track row knows: Subsonic gives no real path,
and a path guessed from names could be somebody else's file. The file goes
first and its rows after it — the other way round the next library scan would
register the album again. The requests stay in the history.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import is_busy, may_change, requests_of_files
from app.core.task_manager import TaskManager, audio_task, lyrics_task
from app.db import repository
from app.db.models import Request, Track
from app.library.audio_files import AUDIO_SUFFIXES
from app.library.rescan import LibraryRescan
from app.library.service import LibraryService
from app.lyrics.word_files import LYRICS_SUFFIXES
from app.singalong.instrumental import remove_instrumental

logger = logging.getLogger(__name__)

# what goes with the last audio file of a folder
_COMPANIONS = frozenset(
    {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".gif",
        *LYRICS_SUFFIXES,
        ".cue",
        ".log",
        ".nfo",
        ".m3u",
        ".m3u8",
    }
)
# tasks that read or write the files of a request
_TASKS = (lyrics_task, audio_task)


class DeletionRefusedError(Exception):
    """The deletion cannot be done; ``reason`` names why."""

    BUSY = "busy"
    NOT_REGISTERED = "not_registered"
    NOT_ALLOWED = "not_allowed"

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Deletion:
    """What is about to go; the modules' hooks get it before the first file."""

    request_ids: frozenset[str]
    paths: frozenset[str]


DeletionHook = Callable[[Deletion], Awaitable[None]]


@dataclass
class _Plan:
    items: list[dict[str, Any]] = field(default_factory=list)
    # path → the name its failure is reported by
    files: dict[str, str] = field(default_factory=dict)
    unknown_tracks: int = 0

    def add(self, songs: Iterable[tuple[str, Track | None]]) -> int:
        """Take the files of ``(title, row)`` pairs; how many were known."""
        known = 0
        for title, row in songs:
            if row is None or not row.file_path:
                self.unknown_tracks += 1
                continue
            known += 1
            self.files.setdefault(row.file_path, title)
        return known


class LibraryDeletion:
    """Says what a deletion would do, and does it."""

    def __init__(
        self,
        library: LibraryService,
        session_factory: async_sessionmaker[AsyncSession],
        music_dir: Path,
        rescan: LibraryRescan,
        task_manager: TaskManager,
        *,
        is_admin: Callable[[int], bool],
        hooks: Sequence[DeletionHook] = (),
        on_deleted: Callable[[], None] = lambda: None,
    ) -> None:
        self._library = library
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._rescan = rescan
        self._task_manager = task_manager
        self._is_admin = is_admin
        self._hooks = list(hooks)
        self._on_deleted = on_deleted
        # two deletions at once could both leave a folder to the other
        self._lock = asyncio.Lock()

    # ─── By the library's ids ─────────────────────────────────────────────────

    async def preview(
        self, albums: Sequence[str], songs: Sequence[str], telegram_user_id: int
    ) -> dict[str, Any]:
        """What deleting these albums and songs would do.

        Raises:
            DeletionRefusedError: it may not or cannot be done.
            ExternalServiceError: Navidrome does not answer or has no such item.
        """
        return await self._describe(
            await self._plan_items(albums, songs), telegram_user_id
        )

    async def delete(
        self, albums: Sequence[str], songs: Sequence[str], telegram_user_id: int
    ) -> dict[str, Any]:
        """Delete them; the preview's answer with what could not be removed."""
        async with self._lock:
            plan = await self._plan_items(albums, songs)
            return await self._carry_out(plan, telegram_user_id)

    async def _plan_items(self, albums: Sequence[str], songs: Sequence[str]) -> _Plan:
        plan = _Plan()
        for album_id in dict.fromkeys(albums):
            album = await self._library.get_album(album_id)
            rows = await self._library.album_track_rows(album)
            known = plan.add(
                (song["title"], rows.get(song["id"])) for song in album["songs"]
            )
            plan.items.append(
                _item("album", album_id, album["name"], album["artist"], known)
            )
        seen: dict[str, dict[str, Track]] = {}
        for song_id in dict.fromkeys(songs):
            song = (await self._library.get_song_facts(song_id)).song
            album_id = song["album_id"]
            if album_id and album_id not in seen:
                album = await self._library.get_album(album_id)
                seen[album_id] = await self._library.album_track_rows(album)
            row = seen.get(album_id or "", {}).get(song_id)
            known = plan.add([(song["title"], row)])
            plan.items.append(
                _item("track", song_id, song["title"], song["artist"], known)
            )
        return plan

    # ─── By a request ─────────────────────────────────────────────────────────

    async def preview_request(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """What deleting the files of a request would do."""
        return await self._describe(
            await self._plan_request(request_id), telegram_user_id
        )

    async def delete_request(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """Delete the files of a request; the request itself stays."""
        async with self._lock:
            plan = await self._plan_request(request_id)
            return await self._carry_out(plan, telegram_user_id)

    async def _plan_request(self, request_id: str) -> _Plan:
        async with self._session_factory() as session:
            row = await repository.get_request_with_tracks(session, request_id)
        plan = _Plan()
        if row is None:
            return plan
        known = plan.add((track.title, track) for track in row.tracks)
        single = row.request_type == "track"
        plan.items.append(
            _item(
                "track" if single else "album",
                row.id,
                (row.track_title if single else row.album_name) or "",
                row.artist_name,
                known,
            )
        )
        return plan

    # ─── The work ─────────────────────────────────────────────────────────────

    async def _check(self, plan: _Plan, telegram_user_id: int) -> list[Request]:
        """The requests that have the files, unless one of them forbids it."""
        if not plan.files:
            raise DeletionRefusedError(DeletionRefusedError.NOT_REGISTERED)
        requests = await requests_of_files(self._session_factory, plan.files)
        if not may_change(requests, telegram_user_id, self._is_admin):
            raise DeletionRefusedError(DeletionRefusedError.NOT_ALLOWED)
        if any(is_busy(one, self._task_manager, _TASKS) for one in requests):
            raise DeletionRefusedError(DeletionRefusedError.BUSY)
        return requests

    async def _describe(self, plan: _Plan, telegram_user_id: int) -> dict[str, Any]:
        requests = await self._check(plan, telegram_user_id)
        free, shared = await asyncio.to_thread(_sizes, list(plan.files))
        return {
            "items": plan.items,
            "tracks": len(plan.files),
            "free_bytes": free,
            "shared_bytes": shared,
            "unknown_tracks": plan.unknown_tracks,
            "requested_by_others": any(
                request.telegram_user_id != telegram_user_id for request in requests
            ),
        }

    async def _carry_out(self, plan: _Plan, telegram_user_id: int) -> dict[str, Any]:
        answer = await self._describe(plan, telegram_user_id)
        requests = await self._check(plan, telegram_user_id)
        deletion = Deletion(
            frozenset(request.id for request in requests), frozenset(plan.files)
        )
        for hook in self._hooks:
            try:
                await hook(deletion)
            except Exception:  # noqa: BLE001 - the files are the user's to delete
                logger.exception("a module's deletion hook failed")
        gone = await asyncio.to_thread(
            remove_library_files, list(plan.files), self._music_dir
        )
        async with self._session_factory() as session:
            await repository.forget_deleted_files(session, gone)
        logger.info(
            "library: %d of %d file(s) deleted by user %s",
            len(gone),
            len(plan.files),
            telegram_user_id,
        )
        self._on_deleted()
        await self._rescan.now()
        failed = [title for path, title in plan.files.items() if path not in gone]
        return {
            **answer,
            "tracks": len(gone),
            "failed": failed,
        }


def _item(
    kind: str, item_id: str, title: str, artist: str | None, tracks: int
) -> dict[str, Any]:
    return {
        "kind": kind,
        "id": item_id,
        "title": title,
        "artist": artist,
        "tracks": tracks,
    }


def _sizes(paths: Iterable[str]) -> tuple[int, int]:
    """Bytes that become free, and bytes another hard link still holds."""
    free = shared = 0
    for path in paths:
        try:
            found = os.stat(path)
        except OSError:
            continue
        if found.st_nlink > 1:
            shared += found.st_size
        else:
            free += found.st_size
    return free, shared


def remove_library_files(paths: Collection[str], music_dir: Path) -> set[str]:
    """Remove audio files with their lyrics; the paths that are gone now.

    Blocking. A path outside the library is never touched. Folders left
    without audio files go too.
    """
    root = music_dir.resolve()
    gone: set[str] = set()
    folders: set[Path] = set()
    for name in paths:
        path = Path(name)
        # the link's own place counts, not what it points at
        real = path.parent.resolve() / path.name
        if root not in real.parents:
            logger.error("not deleted, outside the library: %s", name)
            continue
        if not _unlink(real):
            continue
        gone.add(name)
        if not _has_twin(real):
            for suffix in LYRICS_SUFFIXES:
                _unlink(real.with_suffix(suffix))
            remove_instrumental(real)
        folders.add(real.parent)
    for folder in sorted(folders, key=lambda item: -len(item.parts)):
        _clear_folder(folder, root)
    return gone


def _has_twin(path: Path) -> bool:
    """Whether another audio file uses the same lyrics file."""
    return any(path.with_suffix(suffix).exists() for suffix in AUDIO_SUFFIXES)


def _unlink(path: Path) -> bool:
    try:
        path.unlink(missing_ok=True)
    except OSError as error:
        logger.warning("cannot delete %s: %s", path, error)
        return False
    return True


def _has_audio(folder: Path) -> bool:
    return any(
        Path(name).suffix.lower() in AUDIO_SUFFIXES
        for _root, _dirs, files in os.walk(folder)
        for name in files
    )


def _clear_folder(folder: Path, root: Path) -> None:
    """Remove a folder without music, and its parents while they have none.

    A file of an unknown kind keeps its folder.
    """
    while folder != root and root in folder.parents:
        if folder.exists():
            if _has_audio(folder):
                return
            for entry in list(folder.iterdir()):
                if entry.is_file() and entry.suffix.lower() in _COMPANIONS:
                    _unlink(entry)
            try:
                folder.rmdir()
            except OSError:
                return
        folder = folder.parent
