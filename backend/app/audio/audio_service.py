"""Per-album audio polish orchestration (task ``audio:{id}``).

The :class:`AudioService` ties the audio domain together for one request:
per-track loudness analysis (ffmpeg ebur128), read-only gapless metadata
(LAME tag / FLAC STREAMINFO / edge silence), album-level loudness over the
concatenated program, ReplayGain 2.0 computation and tag writes, database
persistence, and a best-effort Navidrome rescan. It runs as the parallel
best-effort task ``audio:{request_id}`` spawned at every import point,
cancelled by the request canceller, and re-attached by startup recovery.

The service also owns the library-wide backfill run (task ``audio:backfill``):
it plans the request groups that still need analysis and processes them
sequentially with per-group error isolation.

The service NEVER touches the request state machine and NEVER
sends notifications — the audio pipeline is silent by design. Silent
playlist children (``parent_request_id`` set) get FULL audio processing:
the silent-children rule suppresses notifications, never processing.

Idempotency: tracks with ``audio_analyzed_at`` set are never re-analyzed, so
a recovery re-run or a backfill resume never redoes per-track work. The
album pass, however, always covers every analyzed track of the request in
album order (disc, track number): a re-run for one previously failed track
re-measures the whole album and refreshes the album gain of the earlier
tracks. When the album pass fails, the track values are still persisted
with the album gain left ``NULL``. Every
per-track step is exception-guarded: a failed track is logged at WARNING
and left with ``audio_analyzed_at = NULL`` while the rest of the album
completes. The whole body never raises out.

Concurrency: runs for one request are serialized by a per-request lock
(:class:`RequestLocks`), so the backfill and an ``audio:{id}`` task for the
same request never write tags into the same files at once. Runs for
different requests stay parallel.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from contextlib import AsyncExitStack, asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.audio.cover_embedder import CoverEmbedder
from app.audio.ebur128 import Ebur128Analyzer, LoudnessMeasurement
from app.audio.gapless import (
    EdgeSilence,
    GaplessAnalyzer,
    classify_continuous_album,
    parse_lame_tag,
    read_exact_length,
    validate_flac_samples,
)
from app.audio.replaygain import (
    ReplayGainTagger,
    album_gain_values,
    compute_gains,
)
from app.config import Settings
from app.library.rescan import LibraryRescan

logger = logging.getLogger(__name__)


class AudioService:
    """Coordinate per-track analysis, tagging, persistence, and rescan.

    Args:
        session_factory: Async session factory for all database access.
        repository_module: The ``app.db.repository`` module (injected, not
            imported, so tests can substitute a spy).
        analyzer: ffmpeg ebur128 loudness analyzer.
        tagger: ReplayGain 2.0 tag writer (mutagen).
        gapless: Edge-silence analyzer (ffmpeg silencedetect).
        rescan: Has the player scan the library; ``None`` = never.
        settings: Runtime configuration (master switch, concurrency,
            reference loudness, gapless thresholds).
        covers: Puts the folder's cover into each track; ``None`` = never.
        on_analyzed: Awaited with the id of a request whose tracks were
            analyzed for its own sake, not by a backfill.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        repository_module: Any,
        analyzer: Ebur128Analyzer,
        tagger: ReplayGainTagger,
        gapless: GaplessAnalyzer,
        rescan: LibraryRescan | None,
        settings: Settings,
        covers: CoverEmbedder | None = None,
        on_analyzed: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        """Store the injected collaborators."""
        self._session_factory = session_factory
        self._repository = repository_module
        self._analyzer = analyzer
        self._tagger = tagger
        self._gapless = gapless
        self._library_rescan = rescan
        self._settings = settings
        self._covers = covers
        self.on_analyzed = on_analyzed
        self._locks = RequestLocks()

    # ─── Main entrypoint ──────────────────────────────────────────────────────

    def is_working_on(self, request_id: str) -> bool:
        """Whether a run for this request goes on or waits."""
        return self._locks.is_held(request_id)

    @asynccontextmanager
    async def paused_for(self, request_ids: Iterable[str]) -> AsyncIterator[None]:
        """Keep runs of these requests away from their files meanwhile."""
        async with AsyncExitStack() as stack:
            for request_id in sorted(set(request_ids)):
                await stack.enter_async_context(self._locks.hold(request_id))
            yield

    async def process_album_audio(
        self, request_id: str, *, announce: bool = True
    ) -> None:
        """Run the full audio polish pipeline for a request; never raises.

        Runs for the same request are serialized by a per-request lock: the
        backfill (``audio:backfill``), the import / re-analysis task
        (``audio:{id}``) and recovery all enter here, and two concurrent
        runs would write tags into the same files at once. A run that waited
        re-reads the tracks after acquiring the lock, so work the first run
        finished is skipped by the ``audio_analyzed_at`` marker.
        """
        async with self._locks.hold(request_id):
            analyzed = False
            try:
                analyzed = await self._run(request_id)
            except Exception:  # noqa: BLE001 - never crash a background task
                logger.exception("audio pipeline crashed for request=%s", request_id)
        if analyzed and announce and self.on_analyzed is not None:
            try:
                await self.on_analyzed(request_id)
            except Exception:  # noqa: BLE001 - never crash a background task
                logger.exception("after the analysis of request=%s", request_id)

    async def _run(self, request_id: str) -> bool:
        """Drive the pipeline: load, analyze, tag, persist, classify, rescan.

        ``False``: no track was analyzed.
        """
        if not self._settings.audio_polish_enabled:
            logger.info("audio polish disabled; skipping request=%s", request_id)
            return False

        async with self._session_factory() as session:
            request = await self._repository.get_request_with_tracks(
                session, request_id
            )
        if request is None:
            logger.error("audio pipeline: request %s not found; aborting", request_id)
            return False

        tracks = album_order(track for track in request.tracks if track.file_path)
        pending = [track for track in tracks if not track.audio_analyzed_at]
        if not pending:
            logger.info(
                "audio pipeline: request %s has no analyzable tracks; skipping",
                request_id,
            )
            return False

        semaphore = asyncio.Semaphore(self._settings.audio_concurrency)
        results = await asyncio.gather(
            *(self._process_track_bounded(track, semaphore) for track in pending)
        )
        analyzed = [result for result in results if result is not None]
        if not analyzed:
            logger.warning(
                "audio pipeline: request %s produced no analyzed tracks", request_id
            )
            return False

        fresh_ids = {result["track_id"] for result in analyzed}
        previous = [track for track in tracks if track.audio_analyzed_at]
        members = [
            track
            for track in tracks
            if int(track.id) in fresh_ids or track.audio_analyzed_at
        ]
        album_measurement = await self._measure_album(members, analyzed)

        await self._embed_covers(request.source_type, analyzed)
        await self._tag_and_persist(analyzed, album_measurement)
        if album_measurement is not None:
            await self._refresh_album_gain(previous, album_measurement)
        await self._classify_and_persist(
            request_id, album_edges(members, {r["track_id"]: r for r in analyzed})
        )
        await self._rescan(request_id)
        return True

    # ─── Library-wide backfill (task ``audio:backfill``) ─────────────────────

    async def plan_backfill(self, force: bool) -> list[str]:
        """Return the request ids owning tracks that need (re-)analysis.

        The repository returns the distinct request ids, ordered by id.
        """
        async with self._session_factory() as session:
            return await self._repository.list_request_ids_missing_audio(
                session, force=force
            )

    async def run_backfill(self, request_ids: list[str]) -> None:
        """Process each request group sequentially; never raises.

        One broken album never stops the run: every group is exception-
        guarded and the remaining groups still complete. A restart mid-run
        loses only the unprocessed remainder — re-running resumes (the
        ``audio_analyzed_at`` marker skips done work).
        """
        total = len(request_ids)
        logger.info("audio backfill started: %d request group(s)", total)
        for index, request_id in enumerate(request_ids, start=1):
            try:
                await self._log_backfill_progress(index, total, request_id)
                await self.process_album_audio(request_id, announce=False)
            except Exception:  # noqa: BLE001 - per-group isolation
                logger.exception(
                    "audio backfill: request %s failed; continuing", request_id
                )
        logger.info("audio backfill finished: %d group(s) processed", total)

    async def _log_backfill_progress(
        self, index: int, total: int, request_id: str
    ) -> None:
        """Log one album's progress line with its resolved artist/album label."""
        async with self._session_factory() as session:
            request = await self._repository.get_request(session, request_id)
        label = "unknown"
        if request is not None:
            artist = request.artist_name or "Unknown artist"
            album = request.album_name or "Unknown album"
            label = f"{artist} — {album}"
        logger.info("audio backfill %d/%d: %s", index, total, label)

    # ─── Per-track processing ────────────────────────────────────────────────

    async def _process_track_bounded(
        self, track: Any, semaphore: asyncio.Semaphore
    ) -> dict[str, Any] | None:
        """Analyze one track under the semaphore; ``None`` on failure."""
        async with semaphore:
            return await self._process_track(track)

    async def _process_track(self, track: Any) -> dict[str, Any] | None:
        """Analyze one track: loudness, gapless metadata, edge silence.

        Every step is wrapped — a failure logs at WARNING and returns
        ``None`` so the track stays with ``audio_analyzed_at = NULL`` and
        the rest of the album continues.
        """
        track_id = int(track.id)
        file_path = str(track.file_path)
        try:
            measurement = await self._analyzer.analyze_track(file_path)
        except Exception as error:  # noqa: BLE001 - per-track best effort
            logger.warning("audio analysis failed for track %d: %s", track_id, error)
            return None

        enc_delay, enc_padding = await self._gapless_metadata(file_path)
        edges = await self._measure_edges(file_path, track.duration)

        logger.info(
            "audio pipeline: track=%d lufs=%.2f peak=%.2f lra=%.2f",
            track_id,
            measurement.integrated_lufs,
            measurement.true_peak_dbfs,
            measurement.lra,
        )
        return {
            "track_id": track_id,
            "file_path": file_path,
            "measurement": measurement,
            "enc_delay": enc_delay,
            "enc_padding": enc_padding,
            "edges": edges,
        }

    @staticmethod
    async def _gapless_metadata(file_path: str) -> tuple[int | None, int | None]:
        """Read encoder delay/padding for MP3 or validate FLAC samples."""
        suffix = Path(file_path).suffix.lower()
        if suffix == ".mp3":
            info = await asyncio.to_thread(parse_lame_tag, file_path)
            if info is None:
                return None, None
            return info.enc_delay, info.enc_padding
        if suffix == ".flac":
            check = await asyncio.to_thread(validate_flac_samples, file_path)
            if check is not None and not check.sample_count_consistent:
                logger.warning(
                    "flac sample count inconsistent: %s", Path(file_path).name
                )
        return None, None

    async def _measure_edges(self, file_path: str, duration: Any) -> EdgeSilence | None:
        """Measure edge silence; the row's length is only in whole seconds."""
        dur = await asyncio.to_thread(read_exact_length, file_path)
        if dur is None and isinstance(duration, (int, float)) and duration > 0:
            dur = float(duration)

        if dur is None or dur <= 0:
            return None

        try:
            return await self._gapless.measure_edge_silence(file_path, dur)
        except Exception as error:  # noqa: BLE001 - best-effort measurement
            logger.warning(
                "edge silence measurement failed for %s: %s",
                Path(file_path).name,
                error,
            )
            return None

    # ─── Album level ─────────────────────────────────────────────────────────

    async def _measure_album(
        self, members: list[Any], analyzed: list[dict[str, Any]]
    ) -> LoudnessMeasurement | None:
        """Measure the album program over every analyzed track of the request.

        ``members`` are the tracks analyzed in this run and in earlier runs,
        in album order — so a re-run for one previously failed track still
        measures the whole album. A single member delegates to its own
        measurement (the analyzer's single-input shortcut). ``None`` when the
        album pass fails; the track values are still persisted then.
        """
        if len(members) == 1:
            return analyzed[0]["measurement"]
        paths = [str(track.file_path) for track in members]
        try:
            return await self._analyzer.analyze_album(paths)
        except Exception as error:  # noqa: BLE001 - album level is best effort
            logger.warning(
                "album loudness analysis failed: %s; track gains are kept "
                "without album gain",
                error,
            )
            return None

    async def _refresh_album_gain(
        self, previous: list[Any], album_measurement: LoudnessMeasurement
    ) -> None:
        """Rewrite album tags and columns of tracks analyzed in earlier runs.

        Their track-level values stay; only ``REPLAYGAIN_ALBUM_*`` and the
        album columns follow the new whole-album measurement.
        """
        album = album_gain_values(
            album_measurement, self._settings.replaygain_reference_lufs
        )
        for track in previous:
            track_id = int(track.id)
            try:
                await asyncio.to_thread(
                    self._tagger.write_album_tags, str(track.file_path), album
                )
                async with self._session_factory() as session:
                    await self._repository.update_track_album_gain(
                        session,
                        track_id,
                        rg_album_gain=album.gain_db,
                        rg_album_peak=album.peak,
                    )
            except Exception as error:  # noqa: BLE001 - per-track best effort
                logger.warning(
                    "album gain refresh failed for track %d: %s", track_id, error
                )

    async def _embed_covers(
        self, source_type: str | None, analyzed: list[dict[str, Any]]
    ) -> None:
        """Put the folder's cover into the tracks of this run that have none."""
        if self._covers is None or not self._covers.applies_to(source_type):
            return
        for result in analyzed:
            await asyncio.to_thread(self._covers.embed, result["file_path"])

    async def _tag_and_persist(
        self,
        analyzed: list[dict[str, Any]],
        album_measurement: LoudnessMeasurement | None,
    ) -> None:
        """Compute gains, write tags, and persist per-track columns.

        Without an album measurement the album gain/peak are ``NULL`` and no
        album tags are written; the track is still marked analyzed.
        """
        reference = self._settings.replaygain_reference_lufs
        for result in analyzed:
            track_id = result["track_id"]
            try:
                values = compute_gains(
                    result["measurement"], album_measurement, reference
                )
                await asyncio.to_thread(
                    self._tagger.write_tags, result["file_path"], values
                )
                edges = result["edges"]
                async with self._session_factory() as session:
                    await self._repository.update_track_audio(
                        session,
                        track_id,
                        rg_track_gain=values.track_gain_db,
                        rg_album_gain=values.album_gain_db,
                        rg_track_peak=values.track_peak,
                        rg_album_peak=values.album_peak,
                        loudness_lufs=result["measurement"].integrated_lufs,
                        loudness_range_lu=values.track_range_lu,
                        enc_delay=result["enc_delay"],
                        enc_padding=result["enc_padding"],
                        leading_silence_ms=edges.leading_ms if edges else None,
                        trailing_silence_ms=edges.trailing_ms if edges else None,
                        audio_analyzed_at=_utc_now_iso(),
                    )
            except Exception as error:  # noqa: BLE001 - per-track best effort
                logger.warning(
                    "audio tagging/persist failed for track %d: %s", track_id, error
                )

    async def _classify_and_persist(
        self, request_id: str, edges: list[EdgeSilence]
    ) -> None:
        """Classify the album as continuous and persist the verdict."""
        verdict = classify_continuous_album(
            edges,
            min_silence_ms=round(self._settings.gapless_min_silence_s * 1000),
            ratio=self._settings.gapless_continuous_ratio,
        )
        if verdict is None:
            return
        async with self._session_factory() as session:
            await self._repository.update_request_gapless(session, request_id, verdict)

    async def _rescan(self, request_id: str) -> None:
        """Trigger a Navidrome rescan so the tags become visible; best-effort."""
        if self._library_rescan is None:
            return
        try:
            await self._library_rescan.soon()
        except Exception as error:  # noqa: BLE001 - fire-and-forget
            logger.warning(
                "navidrome rescan failed for request=%s: %s", request_id, error
            )


class RequestLocks:
    """Per-request :class:`asyncio.Lock` registry that never grows unbounded.

    An entry exists only while a run holds or waits for its lock; the last
    holder removes it, so finished requests leave nothing behind.
    """

    def __init__(self) -> None:
        """Start with no entries."""
        self._entries: dict[str, tuple[asyncio.Lock, list[int]]] = {}

    @asynccontextmanager
    async def hold(self, request_id: str) -> AsyncIterator[None]:
        """Hold the lock of ``request_id`` for the duration of the block."""
        lock, users = self._entries.setdefault(request_id, (asyncio.Lock(), [0]))
        users[0] += 1
        try:
            if lock.locked():
                logger.info(
                    "audio pipeline: request %s is already being processed; waiting",
                    request_id,
                )
            async with lock:
                yield
        finally:
            users[0] -= 1
            if users[0] == 0:
                self._entries.pop(request_id, None)

    def is_held(self, request_id: str) -> bool:
        """Whether somebody holds or waits for the lock."""
        return request_id in self._entries

    def __len__(self) -> int:
        """Number of requests currently held or waited for."""
        return len(self._entries)


def album_order(tracks: Iterable[Any]) -> list[Any]:
    """Sort tracks into album order: disc, then track number, then id.

    The ORM collection has no ordering, and the album program and the
    continuous-album check both depend on playback order. A missing disc
    counts as disc 1; a missing track number sorts last within its disc.
    """
    return sorted(
        tracks,
        key=lambda track: (
            track.disc_number or 1,
            track.track_number if track.track_number is not None else 10**6,
            int(track.id),
        ),
    )


def album_edges(
    members: list[Any], fresh: dict[int, dict[str, Any]]
) -> list[EdgeSilence]:
    """Edge silences of the album tracks in album order.

    Tracks analyzed in this run use their fresh measurement; tracks from
    earlier runs use their stored ``leading_silence_ms`` /
    ``trailing_silence_ms``. Tracks without a measurement are left out.
    """
    edges: list[EdgeSilence] = []
    for track in members:
        result = fresh.get(int(track.id))
        if result is not None:
            edge = result["edges"]
        elif (
            track.leading_silence_ms is not None
            and track.trailing_silence_ms is not None
        ):
            edge = EdgeSilence(
                leading_ms=int(track.leading_silence_ms),
                trailing_ms=int(track.trailing_silence_ms),
            )
        else:
            edge = None
        if edge is not None:
            edges.append(edge)
    return edges


def _utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(UTC).isoformat()
