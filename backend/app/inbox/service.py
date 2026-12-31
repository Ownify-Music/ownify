"""Run imports: the one that works now, what it did, and the watch.

Every way in — the watch of the inbox, the Mini App, the command line — ends
in :meth:`Inbox.start`. One import runs at a time. It goes folder by folder;
for each album it holds the library scanner's lock, so a scan never meets a
folder that is half filled. What became of every file is remembered
(``inbox_files``): the watch takes only files nobody has met.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.task_manager import TaskManager
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.repository import SeenFile
from app.inbox.albums import (
    FoundFile,
    FoundFolder,
    IncomingAlbum,
    IncomingTrack,
    Reading,
    find_folders,
    group,
    read_folder,
)
from app.inbox.filing import FiledAlbum, Filer, FilingOptions, relative
from app.inbox.polishing import Polisher
from app.inbox.report import DONE, AlbumLine, ImportReport, Outcome, State
from app.library.rescan import LibraryRescan
from app.library.scanner import LibraryScanner, owner_id
from app.pipeline.recovery import OWN_PACE_PREFIX

logger = logging.getLogger(__name__)

IMPORT_TASK = "inbox:import"
WATCH_TASK = "inbox:watch"
NOTIFICATION = "inbox_import_completed"
# somebody who asks knows that the files are there; one being written is not
ASKED_SETTLE_SECONDS = 5.0
# what an import leaves free on the disk
SPARE_BYTES = 1024**3


class Recognizer(Protocol):
    """Names recordings by their sound; returns the tracks in their order."""

    @property
    def enabled(self) -> bool: ...

    # why the last question had no answer
    problem: str | None

    async def identify(self, tracks: list[IncomingTrack]) -> list[IncomingTrack]: ...


class BadFolderError(ValueError):
    """Nothing can be imported from there."""


@dataclass(frozen=True)
class ImportOptions(FilingOptions):
    """What to import and how; ``again`` also takes what was imported once."""

    folder: Path = Path("/data/import")
    dry_run: bool = False
    again: bool = False
    # the watch: only files nobody has met, and only when they are quiet
    watching: bool = False
    # relative path → choice; see ``FilingOptions.decisions``
    choices: dict[str, Any] = field(default_factory=dict)


class Inbox:
    """The import of own files."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
        scanner: LibraryScanner,
        filer: Filer,
        polisher: Polisher,
        rescan: LibraryRescan,
        notifier: TgNotifier | None = None,
        recognizer: Recognizer | None = None,
        *,
        on_changed: Callable[[], None] = lambda: None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings
        self.folder = Path(settings.import_dir)
        self._music_dir = Path(settings.music_dir)
        self._scanner = scanner
        self._filer = filer
        self._polisher = polisher
        self._rescan = rescan
        self._notifier = notifier
        self._recognizer = recognizer
        self._on_changed = on_changed
        self._clock = clock
        self._running = False
        self._stopping = False
        self.report: ImportReport | None = None

    # ─── Starting and stopping ────────────────────────────────────────────────

    @property
    def running(self) -> bool:
        return self._running

    @property
    def recognizes(self) -> bool:
        """Whether recordings are recognised by their sound."""
        return self._recognizer is not None and self._recognizer.enabled

    def defaults(self) -> ImportOptions:
        """The options of the settings."""
        return ImportOptions(
            folder=self.folder,
            strategy=self._settings.import_strategy,
            translate=self._settings.import_translate,
        )

    def check_folder(self, folder: Path) -> Path:
        """The real folder, if one may import from it.

        Raises:
            BadFolderError: it is no folder, or the library and it overlap.
        """
        real, library = folder.resolve(), self._music_dir.resolve()
        if not folder.is_absolute() or not real.is_dir():
            raise BadFolderError(f"no such folder: {folder}")
        if real == library or library in real.parents or real in library.parents:
            raise BadFolderError("the folder and the library overlap")
        return real

    async def start(
        self,
        telegram_user_id: int,
        task_manager: TaskManager,
        options: ImportOptions,
        *,
        notify: bool = True,
    ) -> ImportReport | None:
        """Start an import as a task; ``None`` when one is running."""
        if self._running or task_manager.is_running(IMPORT_TASK):
            return None
        folder = self.check_folder(options.folder)
        choices = {folder / path: choice for path, choice in options.choices.items()}
        options = replace(options, folder=folder, decisions=choices)
        report = self._begin(options)
        await task_manager.spawn(
            IMPORT_TASK,
            self._run(telegram_user_id, options, report, notify),
            supervisor=True,
        )
        return report

    def _begin(self, options: ImportOptions) -> ImportReport:
        self._running, self._stopping = True, False
        self.report = ImportReport(
            id=uuid.uuid4().hex,
            folder=str(options.folder),
            strategy=options.strategy,
            dry_run=options.dry_run,
            started_at=self._clock(),
        )
        return self.report

    def stop(self) -> bool:
        """End the import after the album it works on; whether one runs."""
        self._stopping = self._running
        return self._running

    # ─── The run ──────────────────────────────────────────────────────────────

    async def _run(
        self,
        telegram_user_id: int,
        options: ImportOptions,
        report: ImportReport,
        notify: bool,
    ) -> None:
        try:
            await self._import(telegram_user_id, options, report)
            if report.state == State.RUNNING:
                report.state = State.CANCELLED if self._stopping else State.FINISHED
        except Exception:
            report.state = State.FAILED
            logger.exception("the import of %s failed", options.folder)
        except asyncio.CancelledError:
            report.state = State.CANCELLED
            raise
        finally:
            report.current = None
            report.finished_at = self._clock()
            self._running = False
        if not options.dry_run:
            self._on_changed()
            if notify and self._is_news(report, options):
                await self._tell(telegram_user_id, report, asked=not options.watching)

    async def _import(
        self, telegram_user_id: int, options: ImportOptions, report: ImportReport
    ) -> None:
        folders = await self._new_folders(options, report)
        report.files_total = sum(len(folder.files) for folder in folders)
        for folder in folders:
            if self._stopping:
                return
            report.current = relative(folder.path, options.folder)
            await self._folder(folder, telegram_user_id, options, report)
            if report.state != State.RUNNING:
                return

    async def _new_folders(
        self, options: ImportOptions, report: ImportReport
    ) -> list[FoundFolder]:
        """The folders with the files this import takes."""
        found = await asyncio.to_thread(lambda: list(find_folders(options.folder)))
        paths = [str(file.path) for folder in found for file in folder.files]
        async with self._session_factory() as session:
            seen = await repository.list_seen_files(session, paths)
        settle = (
            self._settings.library_scan_settle_seconds
            if options.watching
            else ASKED_SETTLE_SECONDS
        )
        quiet_before = self._clock() - settle
        folders = []
        for folder in found:
            files = [file for file in folder.files if _is_new(file, seen, options)]
            if not files:
                continue
            # the others were linked into the library, which changes them too
            if FoundFolder(folder.path, files).changed > quiet_before:
                report.settling += len(files)
                continue
            folders.append(FoundFolder(folder.path, files))
        return folders

    async def _folder(
        self,
        folder: FoundFolder,
        telegram_user_id: int,
        options: ImportOptions,
        report: ImportReport,
    ) -> None:
        reading = await asyncio.to_thread(read_folder, folder, options.folder)
        outcomes: dict[Path, Outcome] = {}
        for path in reading.unreadable:
            outcomes[path] = Outcome.UNREADABLE
        albums, unknown = await self._recognized(folder.path, reading)
        if self._recognizer is not None and self._recognizer.problem:
            report.recognition_failed = True
        for track in unknown:
            outcomes[track.path] = Outcome.UNKNOWN
        for path, outcome in outcomes.items():
            report.add_left(relative(path, options.folder), outcome)
        report.files_done += len(outcomes)
        await self._remember(folder, outcomes, options)
        for album in albums:
            if self._stopping or report.state != State.RUNNING:
                return
            filed = await self._album(album, telegram_user_id, options, report)
            if filed is None:
                return
            self._write_down(filed, options, report)
            outcomes = {one.track.path: one.outcome for one in filed.filings}
            await self._remember(folder, outcomes, options)

    async def _recognized(
        self, folder: Path, reading: Reading
    ) -> tuple[list[IncomingAlbum], list[IncomingTrack]]:
        """The albums, with those tracks that were recognised by their sound."""
        if not reading.unknown or self._recognizer is None:
            return reading.albums, reading.unknown
        heard = await self._recognizer.identify(reading.unknown)
        known = [track for track in heard if track.is_known]
        if not known:
            return reading.albums, reading.unknown
        # they may belong to an album the other files have named
        tracks = [track for album in reading.albums for track in album.tracks]
        return group(folder, [*tracks, *known]), [t for t in heard if not t.is_known]

    async def _album(
        self,
        album: IncomingAlbum,
        telegram_user_id: int,
        options: ImportOptions,
        report: ImportReport,
    ) -> FiledAlbum | None:
        """File one album; ``None`` when the disk has no space for it."""
        if options.dry_run:
            return await self._filer.plan(album, options)
        if not await asyncio.to_thread(self._has_space, album, options):
            report.state = State.DISK_FULL
            return None
        async with self._scanner.lock:
            filed = await self._filer.file(
                album,
                options,
                telegram_user_id=telegram_user_id,
                parent_request_id=f"{OWN_PACE_PREFIX}{report.id}",
                root=options.folder,
            )
        if filed.disk_full:
            report.state = State.DISK_FULL
        if filed.request_id is not None or filed.replaced_in:
            await self._polisher.wake(measure=filed.replaced_in)
            await self._rescan.soon()
        return filed

    def _has_space(self, album: IncomingAlbum, options: ImportOptions) -> bool:
        """Whether copies of the files fit, with something to spare."""
        try:
            free = shutil.disk_usage(self._music_dir).free
            size = sum(track.path.stat().st_size for track in album.tracks)
            same_disk = (
                options.folder.stat().st_dev == self._music_dir.stat().st_dev
                and options.strategy != "copy"
            )
        except OSError:
            return True  # what is wrong shows when the files are read
        return free > SPARE_BYTES + (0 if same_disk else size)

    def _write_down(
        self, filed: FiledAlbum, options: ImportOptions, report: ImportReport
    ) -> None:
        """Add what became of an album to the report."""
        brought = 0
        for filing in filed.filings:
            existing = filing.existing
            report.add_left(
                relative(filing.track.path, options.folder),
                filing.outcome,
                relative(existing, self._music_dir) if existing else None,
            )
            brought += filing.outcome in (Outcome.IMPORTED, Outcome.REPLACED)
        report.files_done += len(filed.filings)
        if brought:
            album = filed.album
            report.add_album(
                AlbumLine(
                    artist_name=album.artist,
                    album_name=album.album,
                    title=None if album.album else album.tracks[0].title,
                    target=relative(filed.folder, self._music_dir),
                    tracks=brought,
                )
            )

    async def _remember(
        self,
        folder: FoundFolder,
        outcomes: dict[Path, Outcome],
        options: ImportOptions,
    ) -> None:
        if options.dry_run or not outcomes:
            return
        files = [
            SeenFile(str(file.path), file.size, file.modified_ns, outcomes[file.path])
            for file in folder.files
            if file.path in outcomes
        ]
        async with self._session_factory() as session:
            await repository.remember_seen_files(session, files)

    # ─── The summary ──────────────────────────────────────────────────────────

    @staticmethod
    def _is_news(report: ImportReport, options: ImportOptions) -> bool:
        return not options.watching or report.files_done > 0

    async def _tell(
        self, telegram_user_id: int, report: ImportReport, *, asked: bool
    ) -> None:
        if self._notifier is None:
            logger.info("would notify: %s payload=%s", NOTIFICATION, report.summary())
            return
        try:
            await self._notifier.notify(
                telegram_user_id=telegram_user_id,
                notification_type=NOTIFICATION,
                request_id=IMPORT_TASK,
                payload=report.summary(),
                asked=asked,
            )
        except Exception:  # noqa: BLE001 - a broken bot must never fail an import
            logger.exception("the summary of an import was not delivered")

    # ─── The watch ────────────────────────────────────────────────────────────

    async def run_watch(self, task_manager: TaskManager) -> None:
        """Take up what a restart cut off, then look at the inbox now and then."""
        await asyncio.to_thread(self._remove_leftovers)
        await self._polisher.wake()
        minutes = self._settings.import_watch_minutes
        while minutes > 0:
            try:
                await self._look(task_manager)
            except BadFolderError as error:
                logger.error("IMPORT_DIR is not watched: %s", error)
                return
            except Exception:  # noqa: BLE001 - the next look may go well
                logger.exception("the inbox was not looked at")
            await asyncio.sleep(minutes * 60)

    async def _look(self, task_manager: TaskManager) -> None:
        owner = owner_id(self._settings)
        if owner is None or self._running or not self.folder.is_dir():
            return
        # files are remembered by their real paths
        folder = self.check_folder(self.folder)
        await self._forget_gone(folder)
        options = replace(self.defaults(), folder=folder, watching=True)
        probe = ImportReport("", str(folder), options.strategy, False, 0.0)
        # the report of the last import stays until there is something to do
        if await self._new_folders(options, probe):
            await self.start(owner, task_manager, options)

    async def _forget_gone(self, folder: Path) -> None:
        """Forget files that are not in the inbox any more."""
        async with self._session_factory() as session:
            paths = await repository.list_seen_paths(session, f"{folder}{os.sep}")
            gone = await asyncio.to_thread(
                lambda: [path for path in paths if not Path(path).exists()]
            )
            if gone:
                await repository.forget_seen_files(session, gone)

    def _remove_leftovers(self) -> None:
        for folder in self._music_dir.parent.glob(".inbox-*"):
            shutil.rmtree(folder, ignore_errors=True)


def _is_new(file: FoundFile, seen: dict[str, SeenFile], options: ImportOptions) -> bool:
    """Whether this import takes the file."""
    before = seen.get(str(file.path))
    if (
        before is None
        or options.again
        or (before.size, before.modified_ns) != (file.size, file.modified_ns)
    ):
        return True
    return not options.watching and before.outcome not in DONE
