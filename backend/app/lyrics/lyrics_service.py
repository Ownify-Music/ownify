"""Per-album lyrics pipeline orchestration.

The :class:`LyricsService` runs the post-import lyrics pipeline for a whole
request: it lets the extensions complete the run's track records
(:mod:`app.lyrics.run_hooks`), fetches lyrics through the multi-provider
:class:`~app.lyrics.lyrics_provider.LyricsProvider` (synced LRC first,
plain text as the last-resort fallback), detects the dominant source
language, classifies content-less lyrics as ``instrumental``, optionally
romanizes CJK lines, translates them through the decoupled LLM step
(:meth:`LyricsTranslator.translate_synced` /
:meth:`~LyricsTranslator.translate_plain`) guarded by a per-request
LLM-call budget, scores the synced translation quality by the backfilled-line
ratio, writes ``.ttml`` / ``.txt`` files atomically next to each audio file
(removing a stale lyrics file when the kind changes), triggers a Navidrome
rescan, and finally pushes the closing notification. Every notification
payload echoes the nullable Living Status Card coordinates stored on the
request row so the bot can edit the card instead of sending new messages.

Module split: the per-track work (fetch, detection, translation, scoring,
romanization, file writing) lives in :mod:`app.lyrics.track_lyrics`
(:class:`~app.lyrics.track_lyrics.TrackLyricsProcessor`) with the LLM step in
:mod:`app.lyrics.translation_step`; the run's track records come from
:mod:`app.lyrics.album_tracks`, its outcome from
:mod:`app.lyrics.run_outcome` and its notifications from
:mod:`app.lyrics.lyrics_notifications`. This module owns the album run —
loading the track rows, the bounded fan-out, the rescan and the order of the
notifications. A track that fails unexpectedly is marked ``failed`` by the processor and never aborts the album run, so the
request is always aggregated after every track has finished.

Translation quality scoring: after a successful synced translation the
fuzzy zipper reports how many positions fell back to the original text
(dropped-line backfills plus blanked-non-empty-line fallbacks). When the
backfilled ratio exceeds ``LYRICS_LOW_QUALITY_RATIO`` the track is flagged
``lyrics_status="translated_low_quality"`` — the translated file is ALWAYS
written (the flag never blocks a write) and the outcome still counts as a
success for the request-level aggregation. Plain-text tracks are not scored
(their ±2 line-count tolerance already guards the structure).

Instrumental handling: tracks whose fetched lyrics carry no translatable
content (timecode-only LRC, whitespace-only plain text) or whose provider
lookup missed while the title contains ``instrumental`` are marked
``lyrics_status="instrumental"`` with no lyrics file and no LLM call.
Instrumental is a SUCCESS outcome: a request whose tracks are all
``translated`` / ``instrumental`` finalizes as ``completed``.

CJK romanization: with ``LYRICS_CJK_ROMANIZE`` enabled, every path that writes
the ORIGINAL lyrics (translation disabled, exhausted LLM budget, translation
failure, same-language skip) gives the CJK lines a romanized reading,
``Original (Romaji)`` (pinyin / Hepburn / Revised Romanization per detected
script). The reading is written into the same ``.ttml`` / ``.txt`` file the
track already owns — no sidecar transliteration file is ever created, so the
one-lyrics-file-per-track invariant holds. ``translated`` output is never
romanized: it carries no original text. A line whose romanization fails stays
unromanized and the track still completes.

Closing notification: the run shape decides the envelope. An album run pushes
``lyrics_completed`` with the per-status / per-kind counts; a run that was
started for ONE track (``single_track_id``) pushes ``lyrics_track_retried``
naming the retried track and its resulting status instead — the album summary
would be misleading when a single track was re-run. A run whose track row
disappeared degrades to the album summary so the user still learns the
outcome.

Silent children: when the loaded request row carries a
``parent_request_id`` (a playlist child), the ``lyrics_started``,
``lyrics_completed``, ``lyrics_track_retried``, and crash ``request_failed``
notification sends are skipped (logged at INFO instead). File writes, status
transitions, and the rescan still happen normally — the playlist parent
aggregates outcomes.

Idempotency: concurrency is bounded by a semaphore, every track/request
transition is persisted before side effects are triggered, and runs are safe
to repeat — tracks with a non-pending ``lyrics_status`` are skipped unless a
retranslate caller reset them to pending beforehand, and — outside a
retranslate run — tracks whose ``.ttml`` / ``.txt`` file already exists on
disk are adopted as ``translated`` (with the matching kind) and skipped
before any provider or LLM call is made, so re-requesting an album that is
already on disk never re-spend LLM tokens or delete existing lyrics files.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.limits import Limits
from app.core import journal
from app.core.problems import Problem
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.models import Track
from app.db.statuses import (
    STATUS_FAILED,
    STATUS_PROCESSING_LYRICS,
    TERMINAL_STATES,
)
from app.library.rescan import LibraryRescan
from app.lyrics.album_tracks import records_from_tracks
from app.lyrics.glossary import Glossary
from app.lyrics.language import normalize_language_code
from app.lyrics.llm_client import LlmBudget
from app.lyrics.lyrics_cache import CacheUse
from app.lyrics.lyrics_notifications import (
    PIPELINE_FAILED_ERROR,
    ArtistKnown,
    Estimate,
    LyricsNotifier,
    LyricsRun,
)
from app.lyrics.lyrics_provider import LyricsProvider, LyricsResult
from app.lyrics.run_hooks import WANTED_KEY, LyricsSource, TrackLister
from app.lyrics.run_outcome import outcome_of
from app.lyrics.run_settings import RunSettings, SettingsSource, resolve_run_settings
from app.lyrics.track_lyrics import TrackLyricsProcessor
from app.lyrics.translator import LyricsTranslator

if TYPE_CHECKING:
    from app.remote.events import EventSender

logger = logging.getLogger(__name__)


class LyricsService:
    """Coordinate lyrics fetching, translation, writing, and rescan per request.

    Args:
        session_factory: Async session factory for all database access.
        lyrics_provider: Fetches synced and plain lyrics across multiple
            providers.
        translator: Validated LLM translator (synced and plain flows).
        rescan: Has the player scan the library when given.
        notifier: Best-effort notifier towards tg_bot.
        translation_enabled: Master switch for the LLM translation step.
        target_language: Destination language for translation.
        mode: Translation mode (``translated`` or ``bilingual``).
        concurrency: Bounded tracks processed in parallel.
        scan_trigger: Whether a Navidrome rescan is issued after processing.
        max_llm_calls: Per-request cap on LLM translation calls; non-positive
            disables the guard. When exhausted, remaining tracks are marked
            ``failed`` with their original lyrics written where found.
        detect_language_enabled: Master switch for source-language detection
            and the same-language skip.
        low_quality_ratio: Backfilled-line ratio above which a successfully
            translated synced track is flagged ``translated_low_quality``.
            The translated file is always written regardless of the flag.
        cjk_romanize: Default for embedding ``Original (Romaji)`` into CJK
            lines of the ORIGINAL lyrics (bilingual assembly lives in the
            translator). The reading is written into the track's own lyrics
            file; no sidecar file is created.
        user_settings: The owner's settings (``user_settings`` domain); a
            run uses the owner's target language, mode, translation and
            romanization over the defaults above. ``None`` = defaults only.
        track_lister: The extension that completes the run's records and
            measures missing album tracks (:mod:`app.lyrics.run_hooks`).
        lyrics_sources: The extensions' lyrics sources; each may put a
            source reference on the records it can serve.
        completed_fields: The extensions' fields of ``lyrics_completed``;
            each gets the request row and returns its part of the payload.
        artist_known: Whether an artist card has something to show; the
            summary of a first run offers it.
        limits: Counts the tokens a person's lyrics use; past the limit they
            stay untranslated.
        glossary: How words of an artist are translated; without it the model
            is told only the names of the song.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        lyrics_provider: LyricsProvider,
        translator: LyricsTranslator,
        rescan: LibraryRescan | None = None,
        *,
        notifier: TgNotifier | None = None,
        translation_enabled: bool = True,
        target_language: str = "ru",
        mode: str = "translated",
        concurrency: int = 2,
        scan_trigger: bool = True,
        max_llm_calls: int = 50,
        detect_language_enabled: bool = True,
        low_quality_ratio: float = 0.3,
        cjk_romanize: bool = False,
        user_settings: SettingsSource | None = None,
        track_lister: TrackLister | None = None,
        lyrics_sources: Sequence[LyricsSource] = (),
        completed_fields: Sequence[Callable[[Any], Mapping[str, Any]]] = (),
        artist_known: ArtistKnown | None = None,
        estimate: Estimate | None = None,
        events: EventSender | None = None,
        glossary: Glossary | None = None,
        limits: Limits | None = None,
    ) -> None:
        """Initialize the lyrics pipeline orchestrator."""
        self._session_factory = session_factory
        self._track_lister = track_lister
        self._lyrics_sources = tuple(lyrics_sources)
        self._rescan = rescan
        self._events = events
        self._notifications = LyricsNotifier(
            session_factory,
            notifier,
            translation_enabled=translation_enabled,
            completed_fields=completed_fields,
            artist_known=artist_known,
            estimate=estimate,
        )
        self._defaults = RunSettings(
            target_language=normalize_language_code(target_language),
            mode=mode,
            translate_automatically=True,
            cjk_romanize=cjk_romanize,
        )
        self._limits = limits
        self._user_settings = user_settings
        self._concurrency = max(1, concurrency)
        self._scan_trigger = scan_trigger
        self._max_llm_calls = max_llm_calls
        self._tracks = TrackLyricsProcessor(
            session_factory,
            lyrics_provider,
            translator,
            translation_enabled=translation_enabled,
            detect_language_enabled=detect_language_enabled,
            low_quality_ratio=low_quality_ratio,
            cjk_romanize=cjk_romanize,
            glossary=glossary,
        )

    def set_translation_enabled(self, enabled: bool) -> None:
        """The master switch was turned; the next step of a run obeys it."""
        self._notifications.translation_enabled = enabled
        self._tracks.set_translation_enabled(enabled)

    async def original_of(self, track_id: int) -> LyricsResult | None:
        """The lyrics of a track before any translation, found as a run does."""
        async with self._session_factory() as session:
            track = await session.get(Track, track_id)
            request = track and await repository.get_request_with_tracks(
                session, track.request_id
            )
            if not request or not track.file_path:
                return None
            [record] = records_from_tracks([track])
        record["artist_name"] = record["artist_name"] or request.artist_name
        for lyrics_source in self._lyrics_sources:
            await lyrics_source.assign(request, [record])
        return await self._tracks.fetch_lyrics(record, track.file_path, CacheUse.FOUND)

    # ─── Main entrypoint ──────────────────────────────────────────────────────

    async def process_album_lyrics(
        self,
        request_id: str,
        overrides: Mapping[str, Any] | None = None,
        is_retranslate: bool = False,
        single_track_id: int | None = None,
    ) -> None:
        """Run the full lyrics pipeline for a request; never crashes the task.

        Args:
            request_id: The UUID hex id of the request to process.
            overrides: Optional per-run ``target_language`` / ``mode``
                overrides for a retranslate run; ``None`` values fall back to
                the configured settings and are never persisted globally.
            is_retranslate: Marks the run as a user-requested re-translation;
                it is reflected in the ``lyrics_completed`` payload. Track
                selection still relies on the pending status that the
                retranslate reset left behind. While ``False``, tracks whose
                lyrics file already exists on disk are adopted as-is
                (idempotency) instead of re-calling providers or the LLM.
            single_track_id: Marks the run as a single-track retry of the
                addressed track; the closing notification then reports that
                one track (``lyrics_track_retried``) instead of the album
                summary. ``None`` = an album run.
        """
        try:
            await self._run(request_id, overrides, is_retranslate, single_track_id)
        except Exception:  # noqa: BLE001 - never crash a background task
            logger.exception("lyrics pipeline crashed for request=%s", request_id)
            if await self._set_status(
                request_id,
                STATUS_FAILED,
                error=PIPELINE_FAILED_ERROR,
                error_code=str(Problem.UNEXPECTED),
            ):
                await self._notifications.failure(request_id)

    async def _run(
        self,
        request_id: str,
        overrides: Mapping[str, Any] | None,
        is_retranslate: bool,
        single_track_id: int | None,
    ) -> None:
        """Drive the pipeline: load, backfill paths, process tracks, finalize."""
        started = time.monotonic()
        async with self._session_factory() as session:
            request = await repository.get_request_with_tracks(session, request_id)
        if request is None:
            logger.error("lyrics pipeline: request %s not found; aborting", request_id)
            return
        records = records_from_tracks(request.tracks)
        about = LyricsRun.of(request, is_retranslate, single_track_id)

        if not await self._set_status(request_id, STATUS_PROCESSING_LYRICS):
            logger.info(
                "lyrics pipeline: request %s vanished or is terminal; run skipped",
                request_id,
            )
            return

        if not about.silent:
            await self._notifications.started(about, len(records))

        if self._track_lister is not None:
            records = await self._track_lister.prepare(request, records)
        for lyrics_source in self._lyrics_sources:
            await lyrics_source.assign(request, records)
        run = await resolve_run_settings(
            self._user_settings, about.telegram_user_id, self._defaults, overrides
        )
        for record in records:
            # Unwanted tracks and a "manual" owner are written untranslated
            # (a retranslate / retry run translates them anyway).
            record["translate"] = (
                record.get(WANTED_KEY, True) is not False
                and run.translate_automatically
            )
            record["romanize"] = run.cjk_romanize
            record["album_artist"] = about.artist_name

        if not records:
            logger.warning(
                "lyrics pipeline: request %s has no tracks; skipping", request_id
            )
            await self._finish(about)
            return

        await self._process_tracks(
            request_id, about.telegram_user_id, records, run, is_retranslate
        )

        await self._finish(about)
        journal.record(
            "lyrics_run",
            request_id=request_id,
            tracks=len(records),
            duration_ms=round((time.monotonic() - started) * 1000),
        )

    async def _process_tracks(
        self,
        request_id: str,
        telegram_user_id: int,
        records: list[dict[str, Any]],
        run: RunSettings,
        is_retranslate: bool,
    ) -> None:
        """Every track of a run, within its budget of LLM calls and tokens."""
        meter = None
        if self._limits is not None:
            meter = await self._limits.meter(telegram_user_id)
        budget = LlmBudget(self._max_llm_calls, meter)
        semaphore = asyncio.Semaphore(self._concurrency)

        async def _bounded(track: Mapping[str, Any]) -> str:
            async with semaphore:
                with journal.working_on(
                    request_id=request_id,
                    track_id=track["id"],
                    telegram_user_id=telegram_user_id,
                ):
                    return await self._tracks.process(
                        track, run.target_language, run.mode, budget, is_retranslate
                    )

        try:
            await asyncio.gather(*(_bounded(track) for track in records))
        finally:
            if self._limits is not None:
                await self._limits.save(telegram_user_id)

        if budget.used:
            logger.info(
                "lyrics pipeline: request=%s consumed %d LLM calls (limit=%s)",
                request_id,
                budget.used,
                "unlimited" if budget.limit <= 0 else budget.limit,
            )

    # ─── Finalization ─────────────────────────────────────────────────────────

    async def _finish(self, about: LyricsRun) -> None:
        """Derive the terminal status, rescan, persist, and notify."""
        request_id = about.request_id
        async with self._session_factory() as session:
            request = await repository.get_request_with_tracks(session, request_id)
        final_status, counts = outcome_of(request, self._track_lister)
        if not await self._set_status(request_id, final_status):
            logger.info(
                "lyrics pipeline: request %s turned terminal during the run; "
                "'%s' not persisted, completion not notified",
                request_id,
                final_status,
            )
            return

        if self._events is not None:
            await self._events.lyrics_written(request_id)

        if self._scan_trigger and self._rescan is not None:
            try:
                await self._rescan.soon()
            except Exception:  # noqa: BLE001 - fire-and-forget
                logger.exception("navidrome rescan failed for request=%s", request_id)

        if about.silent:
            logger.info(
                "lyrics pipeline: request %s is a silent playlist child; "
                "lyrics notification suppressed (status=%s)",
                request_id,
                final_status,
            )
            return

        await self._notifications.completion(about, final_status, counts)

    # ─── Persistence helpers ──────────────────────────────────────────────────

    async def _set_status(
        self,
        request_id: str,
        status: str,
        error: str | None = None,
        error_code: str | None = None,
    ) -> bool:
        """Persist a status transition; ``False`` when vanished or terminal.

        The pipeline only ever writes from ``processing_lyrics`` (or the
        ``imported`` it is spawned from), so the write never fires from a
        terminal state: a cancel during the run keeps ``cancelled``.
        """
        async with self._session_factory() as session:
            updated = await repository.update_request_status(
                session,
                request_id,
                status,
                error=error,
                error_code=error_code,
                never_from=TERMINAL_STATES,
            )
            return updated is not None
