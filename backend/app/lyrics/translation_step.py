"""What a track's lyrics become: translated, or the original as it is.

:class:`TranslationStep` asks the model within the budget of the run, judges
a synced translation by the lines the model lost, and falls back to the
original lyrics (with a romanized reading when asked for).
"""

from __future__ import annotations

import asyncio
import logging

from app.core.errors import TranslationError
from app.db.lyrics_statuses import (
    LYRICS_FAILED,
    LYRICS_SYNCED,
    LYRICS_TRANSLATED,
    LYRICS_TRANSLATED_LOW_QUALITY,
    LYRICS_UNTRANSLATED,
)
from app.lyrics.llm_client import LlmBudget, LlmCallLimitError, TokenLimitError
from app.lyrics.lrc import parse_lrc
from app.lyrics.lyrics_provider import LyricsResult
from app.lyrics.prompts import PromptSong
from app.lyrics.romanizer import romanize_document
from app.lyrics.translator import LyricsTranslator

logger = logging.getLogger(__name__)


class TranslationStep:
    """Translates the lyrics of one track, or says why they stay.

    Args:
        translator: Validated LLM translator (synced and plain flows).
        enabled: Master switch for the LLM translation step.
        low_quality_ratio: Backfilled-line ratio above which a successfully
            translated synced track is flagged ``translated_low_quality``.
        cjk_romanize: Embed ``Original (Romaji)`` into CJK lines of the
            original lyrics unless the run says otherwise.
    """

    def __init__(
        self,
        translator: LyricsTranslator,
        *,
        enabled: bool,
        low_quality_ratio: float,
        cjk_romanize: bool,
    ) -> None:
        self.enabled = enabled
        self._translator = translator
        self._low_quality_ratio = low_quality_ratio
        self._cjk_romanize = cjk_romanize

    async def translate_or_original(
        self,
        result: LyricsResult,
        kind: str,
        target_language: str,
        mode: str,
        budget: LlmBudget,
        track_id: int,
        *,
        translate: bool = True,
        romanize: bool | None = None,
        fresh: bool = False,
        song: PromptSong | None = None,
    ) -> tuple[str, str]:
        """Return ``(content, status)`` for writing, applying the LLM step.

        Translation is skipped entirely when disabled on the server or when
        ``translate`` is false (a track the user did not ask for): the
        original is written as ``untranslated`` (a success, translatable
        later by a re-run). The budget is passed down to the LLM client, which
        reserves one call per HTTP attempt (corrective and transport retries
        included). A person whose tokens of the day are used up gets the
        original as ``untranslated``, too. When the per-request budget or the
        daily LLM limit refuses a call (:class:`LlmCallLimitError`), the
        original lyrics are written and the track is marked ``failed`` so the
        request lands on ``completed_partial``. A ``TranslationError`` keeps
        the original lyrics on disk as the fallback for the kind at hand.
        Every one of those ORIGINAL-lyrics paths is romanized when
        ``cjk_romanize`` is enabled — the reading is embedded into the same
        file, never a sidecar.

        A successful synced translation is quality-scored: the fuzzy zipper
        reports the number of positions where the original text was restored
        (dropped-line backfills plus blanked-non-empty-line fallbacks); a
        backfilled ratio above ``LYRICS_LOW_QUALITY_RATIO`` flags the track
        ``translated_low_quality`` — the translated file is still written and
        never romanized. Plain-text tracks are not scored (their ±2
        line-count tolerance already guards the structure).
        """
        original = result.text
        if not self.enabled or not translate:
            return await self.romanized(original, romanize), LYRICS_UNTRANSLATED
        try:
            if kind == LYRICS_SYNCED:
                content, backfilled = await self._translator.translate_synced_detailed(
                    original,
                    target_language,
                    mode,
                    budget=budget,
                    romanize=romanize,
                    fresh=fresh,
                    song=song,
                )
                status = self._score_synced_translation(original, backfilled, track_id)
            else:
                content = await self._translator.translate_plain(
                    original,
                    target_language,
                    mode,
                    budget=budget,
                    romanize=romanize,
                    fresh=fresh,
                    song=song,
                )
                status = LYRICS_TRANSLATED
            return content, status
        except TokenLimitError:
            # not a failure: the user can have it translated another day
            logger.info("lyrics pipeline: track=%d left untranslated", track_id)
            return await self.romanized(original, romanize), LYRICS_UNTRANSLATED
        except LlmCallLimitError as error:
            logger.warning(
                "lyrics pipeline: %s; writing original lyrics for track=%d",
                error.message,
                track_id,
            )
            return await self.romanized(original, romanize), LYRICS_FAILED
        except TranslationError as error:
            logger.warning(
                "lyrics pipeline: translation failed for track=%d; writing original: %s",
                track_id,
                error.message,
            )
            return await self.romanized(original, romanize), LYRICS_FAILED
        except Exception:  # noqa: BLE001 - one broken track must not fail the album
            logger.exception(
                "lyrics pipeline: unexpected translation error for track=%d", track_id
            )
            return await self.romanized(original, romanize), LYRICS_FAILED

    async def romanized(self, content: str, romanize: bool | None = None) -> str:
        """Embed ``Original (Romaji)`` into CJK lines of original lyrics.

        A no-op while ``LYRICS_CJK_ROMANIZE`` is disabled. Applies to the whole
        document (LRC timecodes, metadata headers and empty lines survive) and
        never raises: a line whose romanization fails stays unromanized and the
        track still completes. The document keeps its own path — the track
        never gains a second lyrics file. Runs on a worker thread: the first
        Japanese line loads the MeCab dictionary, which takes seconds.
        """
        if not (self._cjk_romanize if romanize is None else romanize):
            return content
        return await asyncio.to_thread(romanize_document, content)

    def _score_synced_translation(
        self, original: str, backfilled: int, track_id: int
    ) -> str:
        """Flag a translated synced track when too many lines were backfilled.

        ``backfilled`` counts the zip positions where the ORIGINAL text was
        used instead of a translation. The ratio is computed against the
        parsed original line count (0 when the document has no timed lines);
        a ratio strictly above ``LYRICS_LOW_QUALITY_RATIO`` yields
        ``translated_low_quality``, otherwise ``translated``. The caller
        always writes the translated content either way.
        """
        total_lines = len(parse_lrc(original))
        ratio = backfilled / total_lines if total_lines else 0.0
        if ratio > self._low_quality_ratio:
            logger.warning(
                "lyrics pipeline: track=%d backfilled ratio %.2f exceeds %.2f; "
                "flagging translated_low_quality",
                track_id,
                ratio,
                self._low_quality_ratio,
            )
            return LYRICS_TRANSLATED_LOW_QUALITY
        return LYRICS_TRANSLATED
