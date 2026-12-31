"""Per-track lyrics processing for the lyrics pipeline.

:class:`TrackLyricsProcessor` handles ONE track of a request: the pending /
adoption guards, the multi-provider fetch, source-language detection, the
instrumental and same-language shortcuts, the budgeted LLM translation with
synced-quality scoring, CJK romanization of original lyrics, and the atomic
``.ttml`` / ``.txt`` write next to the audio file. It returns the track's
final ``lyrics_status``; the album-level orchestration, aggregation and
notifications live in :mod:`app.lyrics.lyrics_service`.

Failure isolation: :meth:`TrackLyricsProcessor.process` never raises for a
track-local failure (a read-only or full music directory, a database error
on that track's row, an unexpected provider error). The error is logged, the
track is marked ``failed`` (best effort) and the pipeline carries on with the
other tracks, so one broken track can neither fail the whole request nor
leave sibling tracks running after the request was finalized. Task
cancellation still propagates.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.db.lyrics_statuses import (
    LYRICS_FAILED,
    LYRICS_INSTRUMENTAL,
    LYRICS_NOT_FOUND,
    LYRICS_PENDING,
    LYRICS_PLAIN,
    LYRICS_SYNCED,
    LYRICS_TRANSLATED,
    LYRICS_UNTRANSLATED,
    TRANSLATED_STATUSES,
)
from app.db.models import Track
from app.lyrics.language import (
    detect_language,
    is_instrumental_text,
    normalize_language_code,
)
from app.lyrics.llm_client import LlmBudget
from app.lyrics.lrc import parse_lrc
from app.lyrics.lrc_shift import shift_lrc
from app.lyrics.lyrics_cache import CacheUse
from app.lyrics.lyrics_files import (
    as_text,
    is_bilingual,
    read_text_file,
)
from app.lyrics.lyrics_provider import LyricsProvider, LyricsResult
from app.lyrics.prompts import PromptSong, PromptTerm
from app.lyrics.run_hooks import SOURCE_KEY
from app.lyrics.track_files import (
    StoredLyrics,
    adopt_existing_lyrics,
    remove_stale_lyrics,
    store_lyrics,
)
from app.lyrics.translation_step import TranslationStep
from app.lyrics.translator import LyricsTranslator
from app.lyrics.word_files import Languages, follow_lyrics

if TYPE_CHECKING:
    from app.lyrics.glossary import Glossary

logger = logging.getLogger(__name__)

# Case-insensitive title marker for the provider-miss heuristic: a track
# whose lookup returned nothing but whose title contains this substring is
# an interlude no provider indexes — instrumental, not ``not_found``.
_INSTRUMENTAL_TITLE_MARKER = "instrumental"


class TrackLyricsProcessor:
    """Process the lyrics of one track and persist its outcome.

    Args:
        session_factory: Async session factory for track-row access.
        lyrics_provider: Fetches synced and plain lyrics across providers.
        translator: Validated LLM translator (synced and plain flows).
        translation_enabled: Master switch for the LLM translation step.
        detect_language_enabled: Master switch for source-language detection
            and the same-language skip.
        low_quality_ratio: Backfilled-line ratio above which a successfully
            translated synced track is flagged ``translated_low_quality``.
        cjk_romanize: Embed ``Original (Romaji)`` into CJK lines of the
            ORIGINAL lyrics written to the track's own file.
        glossary: How words of the artist are translated.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        lyrics_provider: LyricsProvider,
        translator: LyricsTranslator,
        *,
        translation_enabled: bool,
        detect_language_enabled: bool,
        low_quality_ratio: float,
        cjk_romanize: bool,
        glossary: Glossary | None = None,
    ) -> None:
        """Store the per-track collaborators and switches."""
        self._session_factory = session_factory
        self._lyrics_provider = lyrics_provider
        self._translation = TranslationStep(
            translator,
            enabled=translation_enabled,
            low_quality_ratio=low_quality_ratio,
            cjk_romanize=cjk_romanize,
        )
        self._detect_language_enabled = detect_language_enabled
        self._glossary = glossary

    def set_translation_enabled(self, enabled: bool) -> None:
        """Turn the LLM step on or off; the next track obeys it."""
        self._translation.enabled = enabled

    async def process(
        self,
        record: Mapping[str, Any],
        target_language: str,
        mode: str,
        budget: LlmBudget,
        is_retranslate: bool = False,
    ) -> str:
        """Process one track and return its final lyrics status; never raises.

        Any track-local exception (``OSError`` while writing the lyrics file,
        a database error on the track row, an unexpected provider failure) is
        logged and the track is marked ``failed`` instead of propagating, so
        the sibling tracks finish and the request is aggregated normally.
        ``asyncio.CancelledError`` is not caught.
        """
        try:
            return await self._process(
                record, target_language, mode, budget, is_retranslate
            )
        except Exception:  # noqa: BLE001 - one broken track must not fail the album
            track_id = record.get("id")
            logger.exception(
                "lyrics pipeline: track=%s failed unexpectedly; marking it failed",
                track_id,
            )
            if track_id:
                await self._mark_failed(int(track_id))
            return LYRICS_FAILED

    async def _mark_failed(self, track_id: int) -> None:
        """Persist ``failed`` for a crashed track; a second error is only logged."""
        try:
            await self._update_track(track_id, LYRICS_FAILED)
        except Exception:  # noqa: BLE001 - the row may be unreachable too
            logger.exception(
                "lyrics pipeline: could not mark track=%d failed", track_id
            )

    # ─── Per-track processing ────────────────────────────────────────────────

    async def _handle_fetch_miss(
        self,
        track_id: int,
        lyrics_file_path: str | None,
        title: Any,
    ) -> str:
        """Handle the case where no lyrics were returned by any provider."""
        if self._is_instrumental_title(title):
            return await self._mark_instrumental(track_id, lyrics_file_path)
        await self._update_track(track_id, LYRICS_NOT_FOUND)
        return LYRICS_NOT_FOUND

    async def _handle_same_language_skip(
        self,
        track_id: int,
        track: Track,
        result: Any,
        kind: str,
        file_path: str,
        source_language: str,
        target_language: str,
        romanize: bool | None = None,
        translated_as: str | None = None,
    ) -> str:
        """Persist original content as translated when source matches target."""
        logger.info(
            "lyrics pipeline: track=%d source language %r equals target %r; "
            "skipping the LLM call (same-language skip)",
            track_id,
            source_language,
            target_language,
        )
        content = await self._translation.romanized(result.text, romanize)
        stored = await store_lyrics(
            track.lyrics_file_path,
            Path(file_path),
            kind,
            content,
            result.words,
            Languages(source_language),
        )
        await self._tell_other_rows(track.lyrics_file_path, stored)
        await self._update_track(
            track_id,
            LYRICS_TRANSLATED,
            kind=stored.kind,
            file_path=stored.path,
            source_language=source_language,
            translated_as=translated_as,
        )
        return LYRICS_TRANSLATED

    async def _process(
        self,
        record: Mapping[str, Any],
        target_language: str,
        mode: str,
        budget: LlmBudget,
        is_retranslate: bool = False,
    ) -> str:
        """Process one track and return its final lyrics status (may raise).

        Tracks that were already processed (``lyrics_status != pending``) are
        skipped, which keeps re-runs idempotent — a retranslate caller must
        reset statuses to pending first. Outside a retranslate run, a
        never-processed track (``lyrics_kind`` is ``None``) whose lyrics
        file already exists on disk is adopted as-is (``translated``
        plus the matching kind) before any provider or LLM call; tracks that
        carry a kind are left to the normal flow so a kind switch (e.g. a
        stale ``.txt`` replaced by synced lyrics) can rewrite them. Absent
        lyrics, missing audio files, an exhausted LLM budget, and translation
        failures each land on a tracked outcome; the original lyrics are
        always written when found.

        After a successful fetch the dominant source language is
        detected and persisted on the track row (before any translation
        decision). The instrumental check follows: lyrics with no
        translatable content (timecode-only LRC, whitespace-only plain text)
        or a provider miss on a track whose title contains ``instrumental``
        mark the track ``lyrics_status="instrumental"`` — no file is written
        and no LLM call is made. When the detected code equals the effective
        target language, the LLM call is skipped entirely and the original
        content is written as the final lyrics file with ``lyrics_status=
        "translated"`` (the same-language cost guard).
        """
        track_id = record.get("id")
        if not track_id:
            return LYRICS_NOT_FOUND

        async with self._session_factory() as session:
            track = await session.get(Track, track_id)
        if track is None:
            return LYRICS_NOT_FOUND
        if (track.lyrics_status or LYRICS_PENDING) != LYRICS_PENDING:
            return track.lyrics_status or LYRICS_PENDING

        file_path = track.file_path or record.get("file_path")
        if not file_path:
            await self._update_track(track_id, LYRICS_NOT_FOUND)
            return LYRICS_NOT_FOUND

        if not is_retranslate and track.lyrics_kind is None:
            adopted = await asyncio.to_thread(adopt_existing_lyrics, file_path)
            if adopted is not None:
                return await self._adopt(int(track_id), adopted, target_language)

        asked_for = f"{target_language}:{mode}"
        again = is_retranslate and track.translated_as == asked_for
        result = await self.fetch_lyrics(
            record, file_path, _cache_use(is_retranslate, again)
        )
        if result is None:
            return await self._handle_fetch_miss(
                int(track_id), track.lyrics_file_path, record.get("title")
            )
        async with self._session_factory() as session:
            await repository.update_track_lyrics_source(
                session, int(track_id), result.source, result.provider
            )

        kind = (
            result.kind
            if result.kind in (LYRICS_SYNCED, LYRICS_PLAIN)
            else LYRICS_PLAIN
        )

        source_language = await asyncio.to_thread(
            self._detect_source_language, result.text
        )
        await self._persist_source_language(int(track_id), source_language)

        if self._is_instrumental_content(result):
            return await self._mark_instrumental(int(track_id), track.lyrics_file_path)

        if source_language is not None and self._is_same_language(
            source_language, target_language
        ):
            return await self._handle_same_language_skip(
                int(track_id),
                track,
                result,
                kind,
                file_path,
                source_language,
                target_language,
                romanize=self._romanize_for(record),
                translated_as=asked_for,
            )

        content, status = await self._translation.translate_or_original(
            result,
            kind,
            target_language,
            mode,
            budget,
            int(track_id),
            translate=bool(record.get("translate", True)) or is_retranslate,
            romanize=self._romanize_for(record),
            fresh=again,
            song=await self._song(record, target_language, result.text),
        )

        translated_to = target_language if status in TRANSLATED_STATUSES else None
        stored = await store_lyrics(
            track.lyrics_file_path,
            Path(file_path),
            kind,
            content,
            result.words,
            Languages(source_language, translated_to),
        )
        await self._tell_other_rows(track.lyrics_file_path, stored)
        await self._update_track(
            track_id,
            status,
            kind=stored.kind,
            file_path=stored.path,
            translated_as=asked_for if status in TRANSLATED_STATUSES else None,
        )
        return status

    async def _song(
        self, record: Mapping[str, Any], target_language: str, text: str
    ) -> PromptSong:
        """What the model is told about the track beside its lyrics."""
        artist = record.get("artist_name") or record.get("album_artist") or ""
        terms: tuple[PromptTerm, ...] = ()
        if self._glossary is not None and self._translation.enabled:
            terms = await self._glossary.terms_in(artist, target_language, text)
        return PromptSong(
            artist, record.get("album_name") or "", record.get("title") or "", terms
        )

    @staticmethod
    def _romanize_for(record: Mapping[str, Any]) -> bool | None:
        """The run's romanization choice carried on the record (``None`` =
        the processor's default)."""
        value = record.get("romanize")
        return None if value is None else bool(value)

    @staticmethod
    def _is_instrumental_title(title: Any) -> bool:
        """Return ``True`` when a track title contains ``instrumental``."""
        return isinstance(title, str) and _INSTRUMENTAL_TITLE_MARKER in title.lower()

    @staticmethod
    def _is_instrumental_content(result: LyricsResult) -> bool:
        """Return ``True`` when fetched lyrics carry no translatable content.

        Synced documents are instrumental when every parsed
        :class:`~app.lyrics.lrc.LrcLine` text is empty (timecode-only LRC);
        plain text is instrumental when it is entirely empty/whitespace.
        """
        if result.kind == LYRICS_SYNCED:
            return all(not line.text.strip() for line in parse_lrc(result.text))
        return is_instrumental_text(result.text.splitlines())

    async def _mark_instrumental(self, track_id: int, stale_path: str | None) -> str:
        """Persist the ``instrumental`` outcome: no kind, no file, no LLM call.

        A stale lyrics file left over from a previous run is removed so the
        track never keeps a lyrics file it no longer owns.
        """
        logger.info(
            "lyrics pipeline: track=%d has no translatable content; "
            "marking instrumental",
            track_id,
        )
        await asyncio.to_thread(remove_stale_lyrics, stale_path, "")
        if stale_path:
            await asyncio.to_thread(follow_lyrics, Path(stale_path))
        await self._update_track(track_id, LYRICS_INSTRUMENTAL)
        return LYRICS_INSTRUMENTAL

    def _detect_source_language(self, text: str) -> str | None:
        """Detect the dominant language of fetched lyrics when enabled.

        Returns ``None`` when detection is disabled (``LYRICS_DETECT_LANGUAGE
        =false``) or the detector could not produce a code — the pipeline
        proceeds exactly as before in both cases.
        """
        if not self._detect_language_enabled:
            return None
        return detect_language(text)

    @staticmethod
    def _is_same_language(source_language: str, target_language: str) -> bool:
        """Compare the detected code with the target language (both normalized)."""
        return normalize_language_code(source_language) == normalize_language_code(
            target_language
        )

    async def _persist_source_language(
        self, track_id: int, source_language: str | None
    ) -> None:
        """Persist the detected source language before any translation decision."""
        async with self._session_factory() as session:
            await repository.update_track_source_language(
                session, track_id, source_language
            )

    async def _adopt(
        self, track_id: int, adopted: StoredLyrics, target_language: str
    ) -> str:
        """Take over a lyrics file already on disk; its status, from its text.

        A file in the target language (a translation, or a song in that
        language) or with ``Original / Translated`` lines counts as
        ``translated``; any other file is the untranslated original an
        earlier run wrote, so it stays ``untranslated`` (translatable later)
        and its detected language is kept.
        """
        lyrics_path, kind = adopted
        content = await asyncio.to_thread(read_text_file, lyrics_path) or ""
        text = as_text(content)
        language = await asyncio.to_thread(self._detect_source_language, text)
        status = (
            LYRICS_TRANSLATED
            if is_bilingual(content)
            or (language and self._is_same_language(language, target_language))
            else LYRICS_UNTRANSLATED
        )
        logger.info(
            "lyrics pipeline: track=%d already has %s lyrics on disk (%s, %s); "
            "skipping fetch and translation",
            track_id,
            kind,
            lyrics_path,
            status,
        )
        if status == LYRICS_UNTRANSLATED:
            await self._persist_source_language(track_id, language)
        async with self._session_factory() as session:
            edited_at = await repository.lyrics_edited_at(session, lyrics_path)
        await self._update_track(
            track_id, status, kind=kind, file_path=lyrics_path, edited_at=edited_at
        )
        return status

    async def fetch_lyrics(
        self, record: Mapping[str, Any], file_path: str, use: CacheUse
    ) -> LyricsResult | None:
        """Fetch the best lyrics through the multi-provider lyrics service.

        Synced (LRC) results are preferred; the provider falls back to plain
        text internally when no synced lyrics exist anywhere.
        """
        artist = record.get("artist_name") or ""
        title = record.get("title") or ""
        album = record.get("album_name") or ""
        duration = record.get("duration")
        async with self._session_factory() as session:
            trim = await repository.trim_of(session, file_path)
        # lyrics belong to the whole song: found by its length, then moved
        whole = duration and duration + round(trim.removed_ms / 1000)
        found = await self._lyrics_provider.get_best(
            artist, title, album, whole, source=record.get(SOURCE_KEY), use=use
        )
        if found is None or not trim.removed_ms or found.kind != LYRICS_SYNCED:
            return found
        length = duration * 1000 if duration else None
        return replace(
            found,
            text=shift_lrc(found.text, trim.start_ms, length),
            words=found.words and shift_lrc(found.words, trim.start_ms, length),
        )

    # ─── Persistence ──────────────────────────────────────────────────────────

    async def _tell_other_rows(self, old: str | None, stored: StoredLyrics) -> None:
        """Other requests may have the same track: their rows name its file, too."""
        if old and old != stored.path:
            async with self._session_factory() as session:
                await repository.move_lyrics_file(session, old, *stored)

    async def _update_track(
        self,
        track_id: int,
        lyrics_status: str,
        kind: str | None = None,
        file_path: str | None = None,
        source_language: str | None = None,
        translated_as: str | None = None,
        edited_at: str | None = None,
    ) -> None:
        """Persist a single track's lyrics outcome (status, kind, and file path)."""
        async with self._session_factory() as session:
            await repository.update_track_lyrics_result(
                session,
                track_id,
                lyrics_status,
                kind=kind,
                file_path=file_path,
                source_language=source_language,
                translated_as=translated_as,
                edited_at=edited_at,
            )


def _cache_use(is_retranslate: bool, again: bool) -> CacheUse:
    """What of the remembered lyrics a run may use.

    ``again``: the user asks for the translation the track already has, so
    the lyrics themselves may be the wrong ones. Any other run a user asks
    for searches again only where nothing was found.
    """
    if again:
        return CacheUse.SKIP
    return CacheUse.FOUND if is_retranslate else CacheUse.ANY
