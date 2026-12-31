"""Trimming a track of the library, from the question to the new loudness.

A track is a file and every row that points at it. The file is cut into a
copy first; only when everything about the copy is right does it take the
file's place, the lyrics beside it move, and the rows are told. The path
stays, so for the player it is the same song.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import may_change, requests_of_files
from app.audio.audio_service import AudioService
from app.audio.gapless import GaplessAnalyzer, read_exact_length
from app.config import Settings
from app.core.errors import AudioAnalysisError
from app.core.journal import record
from app.core.task_manager import TaskManager, audio_task, lyrics_task
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.models import Request, Track
from app.db.statuses import TERMINAL_STATES
from app.db.trim_store import SILENCE_KEPT, SILENCE_OFFERED
from app.library.audio_files import instrumental_of
from app.library.rescan import LibraryRescan
from app.pipeline.audio_format import format_fields
from app.singalong.instrumental import remove_instrumental
from app.trim.cutter import TrimError, can_cut, cut_file, discard
from app.trim.lyrics_files import move_lyrics
from app.trim.silence import SHORTEST_MS, Span, span_without_silence
from app.trim.waveform import Waveform, read_waveform, write_listening_copy

logger = logging.getLogger(__name__)

MEASURE_TASK = "trim:measure"
ANALYZE_TASK = "trim:analyze"
QUIET_SECONDS = 10.0
NOTIFICATION = "silence_found"
#: Tracks one message names.
OFFERED_AT_ONCE = 10
# decodings for people who look at a waveform
_DECODINGS = 2
# the length a page was told may differ from the file's by this much
_SAME_LENGTH_MS = 100
_NOTHING_CUT_MS = 50
_TASKS = (lyrics_task, audio_task)

# ``await choose(waveform)``: what to keep
Choose = Callable[[Waveform], Awaitable[Span]]


class TrimRefusedError(Exception):
    """The track is not trimmed; ``reason`` names why."""

    BUSY = "busy"
    NOT_REGISTERED = "not_registered"
    NOT_ALLOWED = "not_allowed"
    INVALID_RANGE = "invalid_range"
    CHANGED = "changed"
    FAILED = "failed"

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Trimmed(NamedTuple):
    """What came of it."""

    duration_ms: int
    removed_ms: int
    lyrics_moved: bool


class TrimService:
    """Cuts tracks, and knows which ones have long silence."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
        gapless: GaplessAnalyzer,
        audio: AudioService,
        task_manager: TaskManager,
        rescan: LibraryRescan,
        notifier: TgNotifier,
        *,
        is_admin: Callable[[int], bool],
        on_changed: Callable[[], None] = lambda: None,
    ) -> None:
        self._session_factory = session_factory
        self._music_dir = Path(settings.music_dir)
        self._timeout = float(settings.ebur128_timeout_seconds)
        self._longer_than = round(settings.silence_suggest_seconds * 1000)
        self._gapless = gapless
        self._audio = audio
        self._task_manager = task_manager
        self._rescan = rescan
        self._notifier = notifier
        self._is_admin = is_admin
        self._on_changed = on_changed
        # one file at a time: each takes a processor for some seconds
        self._lock = asyncio.Lock()
        self._decoding = asyncio.Semaphore(_DECODINGS)
        # requests to analyze anew once nobody trims for a moment
        self._unanalyzed: set[str] = set()
        self._last_trim = 0.0

    # ─── Looking and listening ────────────────────────────────────────────────

    async def offer(
        self, row: Track | None, telegram_user_id: int
    ) -> dict[str, Any] | None:
        """What the page of a track says about trimming it; ``None``: nothing."""
        if row is None or not can_cut(row.file_path):
            return None
        if not may_change(
            await requests_of_files(self._session_factory, [str(row.file_path)]),
            telegram_user_id,
            self._is_admin,
        ):
            return None
        silent = self._has_long_silence(row)
        return {
            "track_id": row.id,
            "leading_ms": row.leading_silence_ms if silent else None,
            "trailing_ms": row.trailing_silence_ms if silent else None,
        }

    def _has_long_silence(self, row: Track) -> bool:
        return (
            self._longer_than > 0
            and row.silence_state is not None
            and row.silence_state != SILENCE_KEPT
            and max(row.leading_silence_ms or 0, row.trailing_silence_ms or 0)
            > self._longer_than
        )

    async def waveform(self, row: Track | None) -> Waveform:
        """The length and the peaks of a track.

        Raises:
            TrimRefusedError: no file, or one that cannot be read.
        """
        path = self._file(row)
        async with self._decoding:
            try:
                return await read_waveform(path, self._timeout)
            except (AudioAnalysisError, OSError) as error:
                logger.warning("no waveform: %s", error)
                raise TrimRefusedError(TrimRefusedError.FAILED) from error

    async def listening_copy(
        self, row: Track | None, target: Path, *, instrumental: bool = False
    ) -> None:
        """Write a small MP3 of a track to ``target``; raises as above."""
        path = self._file(row)
        if instrumental:
            path = instrumental_of(path)
            if not await asyncio.to_thread(path.is_file):
                raise TrimRefusedError(TrimRefusedError.NOT_REGISTERED)
        async with self._decoding:
            try:
                await write_listening_copy(path, target, self._timeout)
            except (AudioAnalysisError, OSError) as error:
                logger.warning("no listening copy: %s", error)
                raise TrimRefusedError(TrimRefusedError.FAILED) from error

    def _file(self, row: Track | None) -> Path:
        if row is None or not row.file_path or not can_cut(row.file_path):
            raise TrimRefusedError(TrimRefusedError.NOT_REGISTERED)
        path = Path(row.file_path)
        root = self._music_dir.resolve()
        if root not in path.parent.resolve().parents and root != path.parent.resolve():
            raise TrimRefusedError(TrimRefusedError.NOT_REGISTERED)
        return path

    # ─── Trimming ─────────────────────────────────────────────────────────────

    async def trim(
        self, row: Track | None, chosen: Span, duration_ms: int, telegram_user_id: int
    ) -> Trimmed:
        """Keep ``chosen`` of a track that was ``duration_ms`` long when chosen.

        Raises:
            TrimRefusedError: it may not or cannot be done; nothing changed.
        """

        async def choose(now: Waveform) -> Span:
            if abs(now.duration_ms - duration_ms) > _SAME_LENGTH_MS:
                raise TrimRefusedError(TrimRefusedError.CHANGED)
            return Span(max(0, chosen.start_ms), min(now.duration_ms, chosen.end_ms))

        return await self._trim(self._file(row), telegram_user_id, choose)

    async def trim_silence(self, track_id: int, telegram_user_id: int) -> Trimmed:
        """Cut the long silence off a track, measured anew; raises as above."""
        path = self._file(await self._row(track_id))

        async def choose(now: Waveform) -> Span:
            edges = await self._gapless.measure_whole(str(path), now.duration_ms / 1000)
            span = span_without_silence(
                now.duration_ms, edges.leading_ms, edges.trailing_ms, self._longer_than
            )
            if span is None:
                raise TrimRefusedError(TrimRefusedError.CHANGED)
            return span

        return await self._trim(path, telegram_user_id, choose)

    async def _trim(self, path: Path, telegram_user_id: int, choose: Choose) -> Trimmed:
        async with self._lock:
            requests = await self._check(path, telegram_user_id)
            ids = [request.id for request in requests]
            async with self._audio.paused_for(ids):
                try:
                    done = await self._cut(path, telegram_user_id, choose)
                except (TrimError, AudioAnalysisError, OSError) as error:
                    logger.warning("not trimmed: %s", error)
                    raise TrimRefusedError(TrimRefusedError.FAILED) from error
        record("track_trimmed", path=str(path), removed_ms=done.removed_ms)
        logger.info("library: %s is %d ms shorter", path.name, done.removed_ms)
        self._on_changed()
        await self._rescan.soon()
        self._unanalyzed.update(ids)
        self._last_trim = asyncio.get_running_loop().time()
        if not self._task_manager.is_running(ANALYZE_TASK):
            await self._task_manager.spawn(ANALYZE_TASK, self._analyze(), True)
        return done

    async def _analyze(self) -> None:
        """Start the analysis of trimmed albums, each once.

        Whoever trims one track often trims the next one of the same album; an
        analysis in between would hold the files and be done for nothing.
        """
        scanned_at = None
        while self._unanalyzed:
            quiet = asyncio.get_running_loop().time() - self._last_trim
            if self._lock.locked() or quiet < QUIET_SECONDS:
                await asyncio.sleep(max(0.05, QUIET_SECONDS - quiet))
                continue
            if scanned_at != self._last_trim:
                # somebody waits to see the new length in the player
                scanned_at = self._last_trim
                await self._rescan.now()
            request_id = self._unanalyzed.pop()
            await self._task_manager.spawn(
                audio_task(request_id), self._audio.process_album_audio(request_id)
            )

    async def _cut(self, path: Path, telegram_user_id: int, choose: Choose) -> Trimmed:
        before = await asyncio.to_thread(os.stat, path)
        now = await read_waveform(path, self._timeout)
        span = await choose(now)
        removed = now.duration_ms - (span.end_ms - span.start_ms)
        if span.end_ms - span.start_ms < SHORTEST_MS or removed < _NOTHING_CUT_MS:
            raise TrimRefusedError(TrimRefusedError.INVALID_RANGE)
        cut = await cut_file(path, span.start_ms, span.end_ms, self._timeout)
        try:
            # a lyrics run may have begun, or the file be another one by now
            await self._check(path, telegram_user_id, pausing=True)
            moved = await asyncio.to_thread(
                _put_in_place, cut.path, path, before, span.start_ms, cut.duration_ms
            )
        except BaseException:
            await asyncio.to_thread(discard, cut.path)
            raise
        await self._cut_instrumental(path, span)
        async with self._session_factory() as session:
            await repository.record_trim(
                session,
                str(path),
                start_ms=span.start_ms,
                removed_ms=now.duration_ms - cut.duration_ms,
                duration_ms=cut.duration_ms,
                values=format_fields(cut.format),
            )
        return Trimmed(cut.duration_ms, now.duration_ms - cut.duration_ms, moved)

    async def _cut_instrumental(self, path: Path, span: Span) -> None:
        """Cut the instrumental like its track, or remove it: it would be late."""
        copy = instrumental_of(path)
        if not await asyncio.to_thread(copy.is_file):
            return
        try:
            cut = await cut_file(copy, span.start_ms, span.end_ms, self._timeout)
            await asyncio.to_thread(os.replace, cut.path, copy)
        except (TrimError, OSError) as error:
            logger.warning("%s goes, it cannot be trimmed: %s", copy.name, error)
            await asyncio.to_thread(remove_instrumental, path)

    async def _check(
        self, path: Path, telegram_user_id: int, *, pausing: bool = False
    ) -> list[Request]:
        """The requests that have the file, unless one of them forbids it.

        ``pausing``: their analysis is kept away already and does not count.
        """
        requests = await requests_of_files(self._session_factory, [str(path)])
        if not requests or not await asyncio.to_thread(path.is_file):
            raise TrimRefusedError(TrimRefusedError.NOT_REGISTERED)
        if not may_change(requests, telegram_user_id, self._is_admin):
            raise TrimRefusedError(TrimRefusedError.NOT_ALLOWED)
        tasks = _TASKS[:1] if pausing else _TASKS
        for request in requests:
            if (
                request.status not in TERMINAL_STATES
                or any(
                    self._task_manager.is_running(name(request.id)) for name in tasks
                )
                or (not pausing and self._audio.is_working_on(request.id))
            ):
                raise TrimRefusedError(TrimRefusedError.BUSY)
        return requests

    async def _row(self, track_id: int) -> Track | None:
        async with self._session_factory() as session:
            return await session.get(Track, track_id)

    # ─── Long silence ─────────────────────────────────────────────────────────

    async def silent_tracks(self, telegram_user_id: int) -> list[dict[str, Any]]:
        """Tracks with long silence this person may trim, each file once."""
        if self._longer_than <= 0:
            return []
        admin = self._is_admin(telegram_user_id)
        async with self._session_factory() as session:
            rows = await repository.list_silent_tracks(
                session,
                self._longer_than,
                telegram_user_id=None if admin else telegram_user_id,
            )
        files: dict[str, dict[str, Any]] = {}
        for track, request in rows:
            if can_cut(track.file_path):
                files.setdefault(str(track.file_path), _described(track, request))
        return list(files.values())

    async def keep_silence(self, track_id: int, telegram_user_id: int) -> None:
        """Never offer to trim the silence of this track again."""
        path = self._file(await self._row(track_id))
        if not may_change(
            await requests_of_files(self._session_factory, [str(path)]),
            telegram_user_id,
            self._is_admin,
        ):
            raise TrimRefusedError(TrimRefusedError.NOT_ALLOWED)
        async with self._session_factory() as session:
            await repository.mark_silence(session, [str(path)], SILENCE_KEPT)

    async def trim_request(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """Cut the long silence off every track of a request.

        One track that cannot be cut does not stop the others; when none
        could be, the reason of the first is raised.
        """
        rows = await self._silent_of(request_id)
        if not rows:
            raise TrimRefusedError(TrimRefusedError.CHANGED)
        removed = 0
        failed: list[str] = []
        first: TrimRefusedError | None = None
        for track, _ in rows:
            try:
                done = await self.trim_silence(track.id, telegram_user_id)
                removed += done.removed_ms
            except TrimRefusedError as refusal:
                first = first or refusal
                failed.append(track.title)
        if first is not None and len(failed) == len(rows):
            raise first
        return {
            "tracks": len(rows) - len(failed),
            "removed_ms": removed,
            "failed": failed,
        }

    async def keep_request(self, request_id: str, telegram_user_id: int) -> None:
        """Leave the silence of every track of a request."""
        for track, _ in await self._silent_of(request_id):
            await self.keep_silence(track.id, telegram_user_id)

    async def _silent_of(self, request_id: str) -> list[tuple[Track, Request]]:
        if self._longer_than <= 0:
            return []
        async with self._session_factory() as session:
            rows = await repository.list_silent_tracks(
                session, self._longer_than, request_id=request_id
            )
        return [(track, request) for track, request in rows if can_cut(track.file_path)]

    async def after_analysis(self, request_id: str) -> None:
        """Tell who requested an album of the long silence in it, once."""
        found = [
            (track, request)
            for track, request in await self._silent_of(request_id)
            if track.silence_state != SILENCE_OFFERED
        ]
        if not found:
            return
        request = found[0][1]
        user = int(request.telegram_user_id)
        # what is processed silently does not write; the Mini App lists it
        if request.parent_request_id or not may_change(
            await requests_of_files(
                self._session_factory, [str(found[0][0].file_path)]
            ),
            user,
            self._is_admin,
        ):
            return
        async with self._session_factory() as session:
            await repository.mark_silence(
                session, [str(track.file_path) for track, _ in found], SILENCE_OFFERED
            )
        await self._notifier.notify(
            telegram_user_id=user,
            notification_type=NOTIFICATION,
            request_id=request_id,
            payload={
                "artist_name": request.artist_name,
                "album_name": request.album_name,
                "count": len(found),
                "tracks": [
                    {
                        "title": track.title,
                        "leading_ms": track.leading_silence_ms or 0,
                        "trailing_ms": track.trailing_silence_ms or 0,
                    }
                    for track, _ in found[:OFFERED_AT_ONCE]
                ],
            },
        )

    async def measure_known(self) -> None:
        """Measure the silence of tracks analyzed before it was measured whole."""
        if self._longer_than <= 0:
            return
        async with self._session_factory() as session:
            paths = await repository.list_unmeasured_silence(session)
        for path in paths:
            try:
                length = await asyncio.to_thread(read_exact_length, path)
                if length is None:
                    continue
                found = await self._gapless.measure_edge_silence(path, length)
            except (AudioAnalysisError, OSError) as error:
                logger.warning("silence not measured: %s", error)
                continue
            async with self._session_factory() as session:
                await repository.store_silence(
                    session, path, found.leading_ms, found.trailing_ms
                )


def _put_in_place(
    copy: Path, path: Path, before: os.stat_result, start_ms: int, length_ms: int
) -> bool:
    """Let the copy take the file's place (blocking); whether lyrics moved."""
    now = os.stat(path)
    if (now.st_mtime_ns, now.st_size) != (before.st_mtime_ns, before.st_size):
        raise TrimRefusedError(TrimRefusedError.CHANGED)
    os.replace(copy, path)
    return move_lyrics(path, start_ms, length_ms)


def _described(track: Track, request: Request) -> dict[str, Any]:
    return {
        "track_id": track.id,
        "title": track.title,
        "artist": track.artist_name or request.artist_name,
        "album": track.album_name or request.album_name,
        "leading_ms": track.leading_silence_ms or 0,
        "trailing_ms": track.trailing_silence_ms or 0,
    }
