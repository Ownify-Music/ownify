"""Library registration: folders of the library that no request knows.

:class:`LibraryScanner` walks ``MUSIC_DIR`` folder by folder. A folder with
audio files becomes a request of its own (``source_type="library"``) unless

- one of its files already belongs to a track (``tracks.file_path``);
- it is the folder of an unfinished request — the folder its tracks lie in,
  or the folder the importer writes its album to;
- something in it changed less than ``LIBRARY_SCAN_SETTLE_SECONDS`` ago (it
  is still being copied) — the next scan takes it.

The request is an album (one file without an album tag: a track) with the
artist and album that most of its files name, and one track per file
(title, number, disc, duration, ISRC from the tags; the format from the
file). It starts at ``importing`` and takes the usual way from there
(:meth:`RequestPipeline.finish_import`): formats, loudness and ReplayGain,
lyrics and their translation by the owner's settings, Navidrome rescan.
Files are never moved or renamed.

Only one scan runs at a time (task ``library:scan``). A scan from the bot
or the schedule ends with the ``library_scan_completed`` notification; when
it registers more than :data:`SUMMARY_THRESHOLD` folders the requests are
silent members of the scan (``parent_request_id = "library-scan:<id>"``),
the summary reports for all of them instead of a card each, and
``library_scan_finished`` follows once every one of them is done. A scan
from the Mini App sends nothing to the chat: the Mini App reads the result
(:meth:`LibraryScanner.status`).
"""

from __future__ import annotations

import asyncio
import logging
import os
import stat
import time
import uuid
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import LIBRARY_SOURCE
from app.config import Settings, admin_user_ids
from app.core.task_manager import TaskManager
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.statuses import COMPLETED_STATES, STATUS_IMPORTING, TERMINAL_STATES
from app.library.audio_files import AUDIO_SUFFIXES, is_instrumental
from app.library.file_tags import FileTags, most_common, read_file_tags
from app.pipeline.file_importer import ImportedTrack, album_folder
from app.pipeline.file_tags_writer import remove_leftovers
from app.pipeline.request_pipeline import RequestPipeline
from app.pipeline.track_tags import TrackTags, fill_missing_tags

logger = logging.getLogger(__name__)

SOURCE_TYPE = LIBRARY_SOURCE
SCAN_TASK = "library:scan"
SCHEDULER_TASK = "library:scheduler"
NOTIFICATION = "library_scan_completed"
FINISHED_NOTIFICATION = "library_scan_finished"
# Silent requests of one scan: how often they are checked, and for how long.
QUIET_POLL_SECONDS = 15.0
QUIET_WATCH_SECONDS = 6 * 3600.0
# More registered folders than this: one summary instead of a card each.
SUMMARY_THRESHOLD = 5
# Folders the summary names; the rest is a count.
SUMMARY_FOLDERS = 10


class ScanRunningError(Exception):
    """A scan is already running."""


@dataclass(frozen=True)
class RegisteredFolder:
    """A folder that became a request."""

    request_id: str
    artist_name: str | None
    album_name: str | None


@dataclass
class ScanReport:
    """What one scan did.

    ``parent_request_id`` is set when the requests are silent members of the
    scan (more than :data:`SUMMARY_THRESHOLD` folders); ``finished_at`` is
    the scan's end (seconds since the epoch).
    """

    registered: list[RegisteredFolder] = field(default_factory=list)
    settling: int = 0
    parent_request_id: str | None = None
    finished_at: float | None = None


@dataclass(frozen=True)
class _Folder:
    """A folder of the library with audio files (by extension)."""

    path: Path
    files: tuple[Path, ...]
    newest_mtime: float


def owner_id(settings: Settings) -> int | None:
    """Whose requests the scheduled scans make: the first administrator."""
    return next(iter(admin_user_ids(settings)), None)


def _owner_of_found(settings: Settings, telegram_user_id: int) -> int:
    """Who owns what this person's scan finds.

    The files were there before: they belong to who runs the server, not to
    who happened to press the button first.
    """
    if telegram_user_id in admin_user_ids(settings):
        return telegram_user_id
    return owner_id(settings) or telegram_user_id


def _walk(music_dir: Path) -> list[_Folder]:
    """Every folder under ``music_dir`` with audio files; hidden ones skipped."""
    folders: list[_Folder] = []
    for root, dirs, files in os.walk(music_dir):
        dirs[:] = sorted(name for name in dirs if not name.startswith("."))
        remove_leftovers(root, files)
        audio = sorted(
            path
            for path in (Path(root) / name for name in files)
            if not path.name.startswith(".")
            and path.suffix.lower() in AUDIO_SUFFIXES
            and not is_instrumental(path)
        )
        changed = {path: at for path in audio if (at := _changed_at(path)) is not None}
        if changed:
            folders.append(_Folder(Path(root), tuple(changed), max(changed.values())))
    return folders


def _changed_at(path: Path) -> float | None:
    """When a file was written; ``None``: a link to nowhere, a pipe, a folder."""
    try:
        info = path.stat()
    except OSError as error:
        logger.warning("library scan: %s left out: %s", path, error)
        return None
    return info.st_mtime if stat.S_ISREG(info.st_mode) else None


def _norm(path: str | Path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def _is_under(path: str, folders: Iterable[str]) -> bool:
    return any(path == folder or path.startswith(folder + os.sep) for folder in folders)


def _fill_names(
    tags: Sequence[FileTags],
    tracks: Sequence[ImportedTrack],
    artist: str | None,
    album: str | None,
) -> None:
    """Write the names a file lacks: the ones the scan settled on.

    Navidrome files a track without artist or album tags under "Unknown";
    only empty keys are written (title, artist, album artist, album), never
    a value the file already has, and never guessed numbers.
    """
    for item, track in zip(tags, tracks, strict=True):
        fill_missing_tags(
            item.path,
            TrackTags(
                title=track.title,
                artist=artist,
                album_artist=artist,
                album=album,
            ),
        )


class LibraryScanner:
    """Register the library's unknown folders as requests.

    Args:
        session_factory: Async session factory for database access.
        settings: ``MUSIC_DIR``, the settle time and the scan interval.
        pipeline: Takes each new request from ``importing`` onward.
        notifier: Delivers the ``library_scan_completed`` summary.
        clock: Seconds since the epoch (tests pass their own).
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
        pipeline: RequestPipeline,
        notifier: TgNotifier | None = None,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings
        self._music_dir = Path(settings.music_dir)
        self._pipeline = pipeline
        self._notifier = notifier
        self._clock = clock
        self._running = False
        # held while a folder of the library is filled or read: a scan never
        # meets an album that an import has only half written
        self.lock = asyncio.Lock()
        self._last: ScanReport | None = None
        self._task_manager: TaskManager | None = None

    @property
    def running(self) -> bool:
        """Whether a scan is running now."""
        return self._running

    @property
    def last_report(self) -> ScanReport | None:
        """What the latest finished scan did (``None`` before the first)."""
        return self._last

    # ─── Triggers ─────────────────────────────────────────────────────────────

    async def start(
        self,
        telegram_user_id: int,
        task_manager: TaskManager,
        *,
        report_empty: bool = True,
        notify: bool = True,
    ) -> bool:
        """Run a scan as task ``library:scan``; ``False`` when one is running.

        ``telegram_user_id`` gets the summary, and owns the new requests if
        they are an administrator (otherwise the first administrator does);
        ``report_empty=False`` (the scheduled scans) sends it only when the
        scan registered something; ``notify=False`` (the Mini App) sends
        nothing to the chat — the result is read with :attr:`last_report`.
        """
        if self._running or task_manager.is_running(SCAN_TASK):
            return False
        self._running = True
        self._task_manager = task_manager
        await task_manager.spawn(
            SCAN_TASK, self._claimed_scan(telegram_user_id, report_empty, notify)
        )
        return True

    async def scan(
        self, telegram_user_id: int, *, report_empty: bool = True
    ) -> ScanReport:
        """Scan now and report; raises :class:`ScanRunningError` if one runs."""
        if self._running:
            raise ScanRunningError
        self._running = True
        return await self._claimed_scan(telegram_user_id, report_empty)

    async def run_scheduler(self, task_manager: TaskManager) -> None:
        """Scan on start, then every ``LIBRARY_SCAN_INTERVAL_HOURS`` (0 = once)."""
        interval = self._settings.library_scan_interval_hours * 3600
        while True:
            owner = owner_id(self._settings)
            if owner is None:
                logger.warning(
                    "library scan skipped: TELEGRAM_ALLOWED_USER_IDS names no owner"
                )
            elif not await self.start(owner, task_manager, report_empty=False):
                logger.info("library scan skipped: a scan is already running")
            if interval <= 0:
                return
            await asyncio.sleep(interval)

    # ─── The scan ─────────────────────────────────────────────────────────────

    async def _claimed_scan(
        self, telegram_user_id: int, report_empty: bool, notify: bool = True
    ) -> ScanReport:
        """The scan body; the caller has set the running flag."""
        try:
            async with self.lock:
                report = await self._scan(telegram_user_id)
            report.finished_at = self._clock()
            self._last = report
            if notify and (report.registered or report_empty):
                await self._report(telegram_user_id, report, asked=report_empty)
            if notify and report.parent_request_id and report.registered:
                await self._watch_quiet_later(telegram_user_id, report)
            return report
        except Exception:
            logger.exception("library scan failed")
            raise
        finally:
            self._running = False

    async def _scan(self, telegram_user_id: int) -> ScanReport:
        known, busy = await self._claimed_paths()
        folders = await asyncio.to_thread(_walk, self._music_dir)
        settle_before = self._clock() - self._settings.library_scan_settle_seconds
        report = ScanReport()
        candidates: list[list[FileTags]] = []
        for folder in folders:
            if any(_norm(path) in known for path in folder.files):
                continue
            if _is_under(_norm(folder.path), busy):
                continue
            if folder.newest_mtime > settle_before:
                report.settling += 1
                continue
            tags = await asyncio.to_thread(self._read_tags, folder.files)
            if tags:
                candidates.append(tags)
        owner = _owner_of_found(self._settings, telegram_user_id)
        parent = (
            f"library-scan:{uuid.uuid4().hex}"
            if len(candidates) > SUMMARY_THRESHOLD
            else None
        )
        report.parent_request_id = parent
        for tags in candidates:
            registered = await self._register(owner, tags, parent)
            if registered is not None:
                report.registered.append(registered)
        logger.info(
            "library scan: %d folder(s) registered, %d still settling",
            len(report.registered),
            report.settling,
        )
        return report

    async def _claimed_paths(self) -> tuple[set[str], set[str]]:
        """Files of every track, and the folders of unfinished requests.

        A request of this scanner still at ``importing`` was cut off by a
        restart (only one scan runs, and it takes every request it creates
        onward at once): it is deleted, and its folder registers again.
        """
        async with self._session_factory() as session:
            unfinished = await repository.list_unfinished_requests_with_tracks(
                session, TERMINAL_STATES
            )
            stale = [
                str(request.id)
                for request in unfinished
                if request.source_type == SOURCE_TYPE
                and request.status == STATUS_IMPORTING
            ]
            if stale:
                logger.warning(
                    "library scan: %d interrupted registration(s) start over",
                    len(stale),
                )
                await repository.delete_requests(session, stale)
            paths = await repository.list_track_file_paths(session)
        known = {_norm(path) for path in paths}
        busy: set[str] = set()
        for request in unfinished:
            if str(request.id) in stale:
                continue
            busy.update(
                _norm(Path(track.file_path).parent)
                for track in request.tracks
                if track.file_path
            )
            if request.artist_name and request.album_name:
                busy.add(
                    _norm(
                        album_folder(
                            self._music_dir, request.artist_name, request.album_name
                        )
                    )
                )
        return known, busy

    @staticmethod
    def _read_tags(files: Sequence[Path]) -> list[FileTags]:
        """The tags of the folder's audio files (files mutagen cannot read drop)."""
        return [tags for path in files if (tags := read_file_tags(str(path)))]

    async def _register(
        self,
        telegram_user_id: int,
        tags: list[FileTags],
        parent_request_id: str | None,
    ) -> RegisteredFolder | None:
        """Create the folder's request at ``importing`` and take it onward."""
        folder = Path(tags[0].path).parent
        album = most_common(item.album for item in tags)
        artist = most_common(item.album_artist for item in tags) or most_common(
            item.artist for item in tags
        )
        is_track = len(tags) == 1 and album is None
        if not is_track:
            album = album or folder.name
            if artist is None and folder.parent != self._music_dir:
                artist = folder.parent.name
        tracks = [
            ImportedTrack(
                file_path=item.path,
                title=item.title or Path(item.path).stem,
                track_number=item.track_number or index,
                duration=item.duration or 0,
                disc_number=item.disc_number,
                format=item.format,
                isrc=item.isrc,
            )
            for index, item in enumerate(tags, start=1)
        ]
        await asyncio.to_thread(_fill_names, tags, tracks, artist, album)
        async with self._session_factory() as session:
            request = await repository.create_request(
                session,
                telegram_user_id,
                SOURCE_TYPE,
                text_query=self._relative(folder),
                parent_request_id=parent_request_id,
                status=STATUS_IMPORTING,
                request_type="track" if is_track else "album",
                artist_name=artist,
                album_name=album,
                track_title=tracks[0].title if is_track else None,
            )
            request_id = str(request.id)
        logger.info(
            "library scan: %s registered as request %s (%d track(s))",
            folder,
            request_id,
            len(tracks),
        )
        if not await self._pipeline.finish_import(request_id, tracks, artist, album):
            return None
        return RegisteredFolder(request_id, artist, album)

    def _relative(self, folder: Path) -> str:
        try:
            return folder.relative_to(self._music_dir).as_posix() or "."
        except ValueError:
            return folder.as_posix()

    # ─── The summary ──────────────────────────────────────────────────────────

    async def _report(
        self, telegram_user_id: int, report: ScanReport, asked: bool
    ) -> None:
        """Tell the result; ``asked`` when the person started the scan."""
        payload: dict[str, Any] = {
            "registered": len(report.registered),
            "settling": report.settling,
            "albums": [
                {"artist_name": item.artist_name, "album_name": item.album_name}
                for item in report.registered[:SUMMARY_FOLDERS]
            ],
        }
        if self._notifier is None:
            logger.info("would notify: %s payload=%s", NOTIFICATION, payload)
            return
        try:
            await self._notifier.notify(
                telegram_user_id=telegram_user_id,
                notification_type=NOTIFICATION,
                request_id=SCAN_TASK,
                payload=payload,
                asked=asked,
            )
        except Exception:  # noqa: BLE001 - a broken bot must never fail a scan
            logger.exception("library scan: the summary was not delivered")

    # ─── Silent requests: one message when all are done ─────────────────────

    async def _watch_quiet_later(
        self, telegram_user_id: int, report: ScanReport
    ) -> None:
        """Watch the scan's silent requests in a task of their own."""
        parent = report.parent_request_id
        if parent is None:
            return
        if self._task_manager is None:
            logger.info("library scan: no task manager; %s not watched", parent)
            return
        await self._task_manager.spawn(
            f"library:quiet:{parent}",
            self.watch_quiet(telegram_user_id, parent, len(report.registered)),
        )

    async def watch_quiet(
        self, telegram_user_id: int, parent_request_id: str, registered: int
    ) -> None:
        """Send ``library_scan_finished`` once every silent request is done.

        Gives up silently after :data:`QUIET_WATCH_SECONDS` (the requests
        keep going; their state is in the Mini App and ``/history``).
        """
        deadline = self._clock() + QUIET_WATCH_SECONDS
        while True:
            async with self._session_factory() as session:
                children = await repository.list_child_requests(
                    session, parent_request_id
                )
            statuses = [child.status for child in children]
            if all(status in TERMINAL_STATES for status in statuses):
                break
            if self._clock() > deadline:
                logger.warning(
                    "library scan %s: silent requests still running; no final message",
                    parent_request_id,
                )
                return
            await asyncio.sleep(QUIET_POLL_SECONDS)
        failed = sum(1 for status in statuses if status not in COMPLETED_STATES)
        payload = {"registered": registered, "failed": failed}
        if self._notifier is None:
            logger.info("would notify: %s payload=%s", FINISHED_NOTIFICATION, payload)
            return
        try:
            await self._notifier.notify(
                telegram_user_id=telegram_user_id,
                notification_type=FINISHED_NOTIFICATION,
                request_id=parent_request_id,
                payload=payload,
            )
        except Exception:  # noqa: BLE001 - a broken bot must never fail a watch
            logger.exception("library scan: the final message was not delivered")
