"""LLM-backed lyrics translator with decoupled fuzzy timecode pairing.

Two flows are supported:

- ``translate_synced``: the LLM never sees LRC timecodes. The source document
  is split into its timecode sequence and numbered text lines, the model
  translates the numbered lines, and the timecodes are zipped back
  programmatically. Count mismatches degrade gracefully inside
  :func:`zip_timecodes_with_text_detailed`. The detailed variant
  (:meth:`LyricsTranslator.translate_synced_detailed`) additionally reports
  how many positions fell back to the original text, which drives the
  translation quality scoring in the pipeline.
- ``translate_plain``: the full unsynced text block is translated as-is; the
  only structural guarantee is a line-count sanity check (the translated
  block must keep its non-empty line count within ±2 of the input) with a
  corrective retry on collapse.

Two output modes exist. ``translated`` replaces every line with its
translation. ``bilingual`` is preserved verbatim: the model emits
``Original / Translated`` pairs and the translator keeps them intact instead
of stripping the original half, with the per-line token budget doubled so the
longer output is not truncated.

With ``cjk_romanize`` enabled the bilingual post-processing additionally embeds
a romanized reading into the original half of every CJK line
(``Original (Romaji) / Translation``), so mixed-script lyrics stay readable to
non-CJK readers inside the very same lyrics file. ``translated`` output is never
romanized — it carries no original text.

A ``cache`` remembers accepted answers (:mod:`app.lyrics.translation_cache`):
the same request does not ask the model twice, and a hit takes nothing from
the budgets. ``fresh=True`` asks the model although an answer is remembered.
A line sung several times gets one translation, whatever the model answered;
``song`` tells it the names and the glossary of the song.
Not remembered: rejected answers, answers to a corrective message, and
answers in which lines were missing.

``TranslationError`` is raised only when every attempt produces an unusable
output — not a numbered list at all (synced) or a persistently collapsed
line structure (plain).
"""

from __future__ import annotations

import logging
import re
import time

from app.core.errors import TranslationError
from app.lyrics.llm_client import LlmBudget, LlmClient
from app.lyrics.lrc import (
    extract_timecodes,
    strip_timecodes_to_numbered,
    zip_timecodes_with_text_detailed,
)
from app.lyrics.prompts import (
    CORRECTIVE_NOTE,
    PLAIN_CORRECTIVE_NOTE,
    PromptSong,
    build_plain_system_prompt,
    build_synced_system_prompt,
)
from app.lyrics.repeated_lines import agree_on_repeated_lines
from app.lyrics.romanizer import BILINGUAL_SEPARATOR, romanize_bilingual_line
from app.lyrics.translation_cache import TranslationCache, request_key

logger = logging.getLogger(__name__)

_TEMPERATURE = 0.3
_BASE_MAX_TOKENS = 400
_TOKENS_PER_LINE = 60
# Bilingual output repeats the original line next to its translation, so the
# per-line token allowance is doubled to keep long albums from being cut off.
_BILINGUAL_TOKENS_PER_LINE = _TOKENS_PER_LINE * 2
_MAX_TOKENS_CAP = 16000
_MAX_LINES = 150
# Character cap on the text sent to the model (timecodes excluded): a wrong
# provider match with a few very long lines is refused as well.
_MAX_CHARS = 12000

# Plain-text line-count sanity: the translated block must keep its non-empty
# line count within ±2 of the input, otherwise the structure collapsed.
_PLAIN_LINE_TOLERANCE = 2
# A plain answer far longer than the input is not a translation (e.g. text
# the lyrics talked the model into writing): output characters may be at
# most this many times the input (bilingual: original + translation), plus
# a small allowance for very short songs.
_PLAIN_LENGTH_FACTOR = {"translated": 3, "bilingual": 5}
_PLAIN_LENGTH_ALLOWANCE = 200

# Numbered-list output line: "12. some text" (leading whitespace tolerated).
# The number and the point may be of the target language ("１．", "١.", "१।").
_NUMBERED_LINE_RE = re.compile(r"^\s*(\d+)[.．。、।]\s?(.*)$")

# Direction marks a model puts around right-to-left lines; the player's own
# text layout needs none, and one in front of the number hides it.
_DIRECTION_MARKS_RE = re.compile("[\u200e\u200f\u061c\u202a-\u202e\u2066-\u2069]")
# The full-width slash an East Asian answer may separate the halves with.
_WIDE_SEPARATOR_RE = re.compile(r"\s*／\s*")

# One ideograph says about as much as three letters, a kana or a hangul
# syllable as two: the length limit counts them so.
_IDEOGRAPH_RE = re.compile("[\u3400-\u9fff]")
_SYLLABLE_RE = re.compile("[\u3040-\u30ff\uac00-\ud7af]")

# Whole-line metadata header such as [ti:Title]; the key must not start with
# a digit so bare timecodes are never mistaken for metadata headers.
_METADATA_HEADER_RE = re.compile(r"\[(?!\d)([^\]:]+):([^\]]*)\]")

_BILINGUAL_MODE = "bilingual"


def strip_markdown_fences(text: str) -> str:
    """Remove wrapping markdown code fences and surrounding whitespace."""
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    lines = stripped.splitlines()[1:]
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[-1].strip().startswith("```"):
        lines.pop()
    return "\n".join(lines).strip()


def parse_numbered_lines(text: str) -> list[tuple[int, str]] | None:
    """Parse a numbered list into ``(number, text)`` pairs.

    Every non-empty output line must match the ``N. text`` pattern; blank
    lines are ignored. Returns ``None`` when the output is prose (some line
    matches nothing or there is no numbered line at all) so the caller can
    retry with the corrective note.
    """
    pairs: list[tuple[int, str]] = []
    for raw_line in text.splitlines():
        line = _DIRECTION_MARKS_RE.sub("", raw_line)
        if not line.strip():
            continue
        match = _NUMBERED_LINE_RE.match(line)
        if match is None:
            return None
        pairs.append((int(match.group(1)), match.group(2).strip()))
    return pairs or None


def align_numbered_lines(pairs: list[tuple[int, str]], total: int) -> list[str]:
    """Place numbered LLM output at the positions its numbers name.

    The prompt numbers the source lines ``1..total``. Each text goes to the
    position its number names and every number the model skipped becomes
    ``""`` — the zip step then restores the original text there and counts it
    as backfilled, so a dropped line 5 no longer shifts lines 6..N onto the
    wrong timecodes. Numbers above ``total`` are extra lines and are dropped;
    duplicate numbers keep their first text.

    A number below 1 (the model renumbered from 0) means the numbers cannot
    be trusted as positions, so the texts are used in their returned order.
    """
    if any(number < 1 for number, _ in pairs):
        logger.warning("LLM numbered lines from 0; pairing by output order")
        return [text for _, text in sorted(pairs, key=lambda item: item[0])]
    extra = sum(1 for number, _ in pairs if number > total)
    if extra:
        logger.warning(
            "LLM returned %d lines numbered beyond %d; dropped", extra, total
        )
    by_number: dict[int, str] = {}
    for number, text in pairs:
        if number <= total:
            by_number.setdefault(number, text)
    missing = [number for number in range(1, total + 1) if number not in by_number]
    if missing:
        logger.warning(
            "LLM omitted %d of %d numbered lines (%s); their original text is kept",
            len(missing),
            total,
            ", ".join(str(number) for number in missing[:10]),
        )
    return [by_number.get(number, "") for number in range(1, total + 1)]


def build_numbered_user_message(lines: list[str]) -> str:
    """Render text lines as the numbered user message; empty lines as ``N. ``."""
    return "\n".join(f"{index}. {text}" for index, text in enumerate(lines, start=1))


def extract_meta(raw: str) -> dict[str, str]:
    """Collect metadata headers (``[ti:...]``) from a raw LRC document.

    Only whole-line headers are collected, in document order, so the
    serializer can re-emit them ahead of the timed lines.
    """
    meta: dict[str, str] = {}
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = _METADATA_HEADER_RE.fullmatch(stripped)
        if match is not None:
            meta.setdefault(match.group(1), match.group(2).strip())
    return meta


def split_bilingual(text: str) -> str:
    """Return the translated half of a ``Original / Translated`` line.

    Uses the last separator so originals containing `` / `` survive; lines
    without a separator are returned unchanged. Only applied in
    ``translated`` mode — ``bilingual`` output is kept verbatim (optionally
    with a romanized reading embedded in the original half).
    """
    if BILINGUAL_SEPARATOR in text:
        return text.rsplit(BILINGUAL_SEPARATOR, 1)[1].strip()
    return text


def plain_separator(line: str) -> str:
    """A bilingual line with the separator the lyrics files use.

    Only a line without one is changed, and only at its last full-width slash:
    the original half may contain slashes of its own.
    """
    if BILINGUAL_SEPARATOR in line:
        return line
    slashes = list(_WIDE_SEPARATOR_RE.finditer(line))
    if not slashes:
        return line
    last = slashes[-1]
    return f"{line[: last.start()]}{BILINGUAL_SEPARATOR}{line[last.end() :]}"


def text_weight(text: str) -> int:
    """The length of a text in letters, whatever its script."""
    ideographs = len(_IDEOGRAPH_RE.findall(text))
    return len(text) + 2 * ideographs + len(_SYLLABLE_RE.findall(text))


def plain_output_problem(source: str, output: str, line_count: int, mode: str) -> str:
    """Why a plain LLM answer is rejected, or ``""`` when it is acceptable.

    The answer must keep the non-empty line count within
    ``_PLAIN_LINE_TOLERANCE`` and must not be far longer than the input
    (``_PLAIN_LENGTH_FACTOR``) — lyrics are untrusted text, and an answer
    that is no longer a translation must not replace the lyrics file.
    """
    if not output:
        return "empty output"
    output_lines = count_non_empty_lines(output)
    if abs(output_lines - line_count) > _PLAIN_LINE_TOLERANCE:
        return (
            f"line structure changed: {output_lines} non-empty output lines "
            f"vs {line_count} input lines"
        )
    factor = _PLAIN_LENGTH_FACTOR.get(mode, _PLAIN_LENGTH_FACTOR["translated"])
    limit = text_weight(source.strip()) * factor + _PLAIN_LENGTH_ALLOWANCE
    length = text_weight(output)
    if length > limit:
        return f"output too long: {length} characters (limit {limit})"
    return ""


def _plain_answer(raw: str) -> str:
    """A plain answer without fences and direction marks."""
    return strip_markdown_fences(_DIRECTION_MARKS_RE.sub("", raw))


def count_non_empty_lines(text: str) -> int:
    """Count non-blank lines in a text block (plain-text sanity metric)."""
    return sum(1 for line in text.splitlines() if line.strip())


def exceeds_size_limit(line_count: int, char_count: int, kind: str) -> bool:
    """Whether a lyrics text is too large to send to the model (cost guard).

    Logs the reason when the text is above ``_MAX_LINES`` lines or
    ``_MAX_CHARS`` characters; the caller then skips translation.
    """
    if line_count > _MAX_LINES:
        logger.warning(
            "Translation skipped: %s text has %d lines, above the %d-line limit",
            kind,
            line_count,
            _MAX_LINES,
        )
        return True
    if char_count > _MAX_CHARS:
        logger.warning(
            "Translation skipped: %s text has %d characters, above the "
            "%d-character limit",
            kind,
            char_count,
            _MAX_CHARS,
        )
        return True
    return False


class LyricsTranslator:
    """Translate lyrics through a decoupled LLM step.

    ``translate_synced`` handles LRC documents: the timecode sequence is
    carried aside, numbered text-only lines go to the model, and the
    timecodes are zipped back programmatically with graceful degradation.
    Documents without timed lines or above the size limit are returned
    untouched (cost guard). In ``bilingual`` mode the model's
    ``Original / Translated`` pairs are kept verbatim in the timed lines,
    backed by a doubled per-line token budget. ``translate_plain`` handles
    unsynced text blocks: the full text is translated and guarded by a
    line-count sanity check; empty input and input above the size limit are
    returned untouched. Both flows
    strip markdown fences and retry with a corrective note;
    ``TranslationError`` is raised only when every attempt produces an
    unusable output — the caller remains responsible for writing the
    original lyrics as fallback.
    """

    def __init__(
        self,
        llm_client: LlmClient,
        model: str,
        max_retries: int = 2,
        timeout_seconds: float = 120.0,
        cjk_romanize: bool = False,
        cache: TranslationCache | None = None,
    ) -> None:
        """Initialize the translator around a shared LLM client.

        ``cjk_romanize`` enables the ``Original (Romaji)`` embedding in
        ``bilingual`` output; it never touches ``translated`` output.
        """
        self._llm_client = llm_client
        self._model = model
        self._attempts = max(1, max_retries + 1)
        self._timeout_seconds = timeout_seconds
        self._cjk_romanize = cjk_romanize
        self._cache = cache

    async def translate_synced_detailed(
        self,
        lrc_raw: str,
        target_language: str,
        mode: str = "translated",
        budget: LlmBudget | None = None,
        romanize: bool | None = None,
        fresh: bool = False,
        song: PromptSong | None = None,
    ) -> tuple[str, int]:
        """Return ``(translated_lrc, backfilled_count)`` for ``lrc_raw``.

        The LLM receives numbered text lines without timecodes and returns
        numbered translated lines; the original timecode sequence is
        re-attached by :func:`zip_timecodes_with_text_detailed`, which never
        raises on a count mismatch. ``backfilled_count`` is the number of
        positions where the original text was used instead of a translation
        (dropped-line backfills plus blanked-non-empty-line fallbacks) — the
        quality-scoring signal for the pipeline. In ``bilingual`` mode the
        ``Original / Translated`` pairs are preserved as-is in the timed
        lines (with a romanized reading embedded when ``cjk_romanize`` is
        set). Raises ``TranslationError`` only when every attempt produces an
        output that is not a numbered list at all.
        """
        timecodes = extract_timecodes(lrc_raw)
        original_lines = strip_timecodes_to_numbered(lrc_raw)
        if not timecodes:
            logger.warning("Translation skipped: document has no timed lines")
            return lrc_raw, 0
        text_chars = sum(len(line) for line in original_lines)
        if exceeds_size_limit(len(timecodes), text_chars, "synced"):
            return lrc_raw, 0

        system_prompt = build_synced_system_prompt(
            target_language,
            mode,  # type: ignore[arg-type]
            song,
        )
        base_user_message = build_numbered_user_message(original_lines)
        meta = extract_meta(lrc_raw)
        max_tokens = self.compute_max_tokens(len(timecodes), mode)
        key = request_key(system_prompt, base_user_message, self._model, max_tokens)

        def _joined(pairs: list[tuple[int, str]]) -> tuple[str, int]:
            aligned = align_numbered_lines(pairs, len(timecodes))
            if mode == _BILINGUAL_MODE:
                lines = [plain_separator(text.strip()) for text in aligned]
                self._warn_missing_separators(lines, "synced")
            else:
                lines = [split_bilingual(text) for text in aligned]
            lines = agree_on_repeated_lines(
                original_lines, lines, bilingual=mode == _BILINGUAL_MODE
            )
            return zip_timecodes_with_text_detailed(
                timecodes,
                self._romanize_bilingual_lines(lines, romanize),
                original_lines,
                meta,
            )

        remembered = None if fresh else await self._remembered(key)
        if remembered is not None:
            pairs = parse_numbered_lines(strip_markdown_fences(remembered))
            if pairs is not None:
                return _joined(pairs)

        user_message = base_user_message
        last_error = ""
        for attempt in range(1, self._attempts + 1):
            started = time.monotonic()
            raw_output = await self._llm_client.chat_completion(
                system_prompt,
                user_message,
                temperature=_TEMPERATURE,
                max_tokens=max_tokens,
                timeout=self._timeout_seconds,
                budget=budget,
            )
            logger.info(
                "LLM translation attempt %d/%d completed in %.2fs (%d lines, model=%s)",
                attempt,
                self._attempts,
                time.monotonic() - started,
                len(timecodes),
                self._model,
            )
            pairs = parse_numbered_lines(strip_markdown_fences(raw_output))
            if pairs is None:
                last_error = "output is not a numbered list"
                logger.warning(
                    "LLM output rejected on attempt %d/%d: %s",
                    attempt,
                    self._attempts,
                    last_error,
                )
                user_message = f"{CORRECTIVE_NOTE}\n\n{base_user_message}"
                continue
            document, backfilled = _joined(pairs)
            if attempt == 1 and backfilled == 0:
                await self._remember(key, raw_output)
            return document, backfilled
        raise TranslationError(
            f"LLM output was not a numbered list after {self._attempts} attempts: {last_error}",
            details={"model": self._model, "line_count": len(timecodes)},
        )

    async def translate_plain(
        self,
        plain_text: str,
        target_language: str,
        mode: str = "translated",
        budget: LlmBudget | None = None,
        romanize: bool | None = None,
        fresh: bool = False,
        song: PromptSong | None = None,
    ) -> str:
        """Return the translated plain-text block for ``plain_text``.

        The full text is sent as the user message (no numbering, no LRC) and
        the response must keep its non-empty line count within ±2 of the
        input; a collapsed or inflated structure triggers a corrective retry
        and, when every attempt fails the sanity check, raises
        ``TranslationError``. In bilingual mode the model returns
        ``Original / Translated`` per line and that format is preserved
        verbatim in the returned text (plus a romanized reading of CJK
        originals when ``cjk_romanize`` is set). Text above ``_MAX_LINES``
        non-empty lines or ``_MAX_CHARS`` characters is returned untouched
        without an LLM call (cost guard).
        """
        line_count = count_non_empty_lines(plain_text)
        if line_count == 0:
            logger.warning("Translation skipped: plain text is empty")
            return plain_text
        if exceeds_size_limit(line_count, len(plain_text.strip()), "plain"):
            return plain_text

        system_prompt = build_plain_system_prompt(
            target_language,
            mode,  # type: ignore[arg-type]
            song,
        )
        base_user_message = plain_text
        max_tokens = self.compute_max_tokens(line_count, mode)
        key = request_key(system_prompt, base_user_message, self._model, max_tokens)
        remembered = None if fresh else await self._remembered(key)
        if remembered is not None:
            return self._finished_plain(_plain_answer(remembered), mode, romanize)

        user_message = base_user_message
        last_error = ""
        for attempt in range(1, self._attempts + 1):
            started = time.monotonic()
            raw_output = await self._llm_client.chat_completion(
                system_prompt,
                user_message,
                temperature=_TEMPERATURE,
                max_tokens=max_tokens,
                timeout=self._timeout_seconds,
                budget=budget,
            )
            logger.info(
                "LLM plain translation attempt %d/%d completed in %.2fs (%d lines, model=%s)",
                attempt,
                self._attempts,
                time.monotonic() - started,
                line_count,
                self._model,
            )
            output = _plain_answer(raw_output)
            last_error = plain_output_problem(plain_text, output, line_count, mode)
            if not last_error:
                if attempt == 1:
                    await self._remember(key, raw_output)
                return self._finished_plain(output, mode, romanize)
            logger.warning(
                "LLM plain output rejected on attempt %d/%d: %s",
                attempt,
                self._attempts,
                last_error,
            )
            user_message = f"{PLAIN_CORRECTIVE_NOTE}\n\n{base_user_message}"
        raise TranslationError(
            f"LLM plain output failed line-count sanity after {self._attempts} attempts: {last_error}",
            details={"model": self._model, "line_count": line_count},
        )

    async def _remembered(self, key: str) -> str | None:
        """The accepted answer to this very request, if there was one."""
        answer = None if self._cache is None else await self._cache.find(key)
        if answer is not None:
            logger.info("LLM answer taken from the cache (model=%s)", self._model)
        return answer

    async def _remember(self, key: str, answer: str) -> None:
        if self._cache is not None:
            await self._cache.store(key, model=self._model, answer=answer)

    def _finished_plain(self, output: str, mode: str, romanize: bool | None) -> str:
        """An accepted plain answer as the lyrics file has it."""
        if mode != _BILINGUAL_MODE:
            return output
        output = "\n".join(map(plain_separator, output.split("\n")))
        self._warn_missing_separators(
            [line for line in output.splitlines() if line.strip()], "plain"
        )
        return self._romanize_bilingual_block(output, romanize)

    def _romanize_bilingual_lines(
        self, lines: list[str], romanize: bool | None = None
    ) -> list[str]:
        """Embed ``Original (Romaji)`` into bilingual lines when enabled.

        Applies only in ``bilingual`` mode, which the callers branch on before
        invoking it; ``translated`` output flows through untouched because the
        original text is not part of the document.
        """
        if not self._romanizes(romanize):
            return lines
        return [romanize_bilingual_line(line) for line in lines]

    def _romanize_bilingual_block(self, text: str, romanize: bool | None = None) -> str:
        """Embed ``Original (Romaji)`` into a whole bilingual plain-text block.

        Splitting on ``"\\n"`` (not ``splitlines``) preserves the exact line
        structure, including a trailing newline; empty lines stay empty.
        """
        if not self._romanizes(romanize):
            return text
        return "\n".join(romanize_bilingual_line(line) for line in text.split("\n"))

    def _romanizes(self, romanize: bool | None) -> bool:
        """The run's romanization choice, or the configured default."""
        return self._cjk_romanize if romanize is None else romanize

    @staticmethod
    def _warn_missing_separators(lines: list[str], source: str) -> None:
        """Warn when bilingual lines lack the ``Original / Translated`` separator."""
        missing = sum(1 for line in lines if line and BILINGUAL_SEPARATOR not in line)
        if missing:
            logger.warning(
                "LLM bilingual output (%s): %d of %d lines missing the %r separator",
                source,
                missing,
                len(lines),
                BILINGUAL_SEPARATOR,
            )

    @staticmethod
    def compute_max_tokens(line_count: int, mode: str = "translated") -> int:
        """Bound the worst-case completion cost for ``line_count`` lines.

        ``translated`` mode budgets ``400 + 60`` tokens per line; ``bilingual``
        mode doubles the per-line allowance. The result is hard-capped.
        """
        per_line = (
            _BILINGUAL_TOKENS_PER_LINE if mode == _BILINGUAL_MODE else _TOKENS_PER_LINE
        )
        return min(_BASE_MAX_TOKENS + per_line * line_count, _MAX_TOKENS_CAP)
