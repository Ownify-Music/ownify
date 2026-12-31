"""Pure-Python utilities for the LRC synchronized-lyrics format.

Canonical form used across the project:

- Timestamp: ``[mm:ss.xx]`` with two-digit centiseconds.
- Serialized lines use ``[mm:ss.xx] text`` with exactly one mandatory space
  between the timestamp bracket and the (left-stripped) text; timecode-only
  lines keep no trailing space.
- Multi-timestamp lines (``[00:12.00][00:45.00]text``) are split into separate
  single-timestamp lines on parse.
- Metadata header lines (``[ti:]``, ``[ar:]``, ``[al:]``, ``[by:]``,
  ``[offset:]`` ...) are stripped on parse and re-emitted by the serializer.
- Empty text lines (timecode only) are preserved: they mark instrumental gaps.
- Encoding: UTF-8, ``\\n`` line endings, trailing newline.

The parser is tolerant (accepts 1-3 fractional digits and legacy ``ss:xx``
separators found in real-world sources); the validator is strict and enforces
the canonical ``[mm:ss.xx]`` syntax only.

The fuzzy-pairing helpers (``extract_timecodes``, ``strip_timecodes_to_numbered``
and ``zip_timecodes_with_text_detailed``) support the decoupled translation flow: the
timecode sequence is carried from the original document to the translated one
programmatically, so the LLM never sees or produces LRC syntax. The detailed
zip variant additionally reports how many positions fell back to the original
text, which drives the translation quality scoring in the pipeline.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(slots=True, frozen=True)
class LrcLine:
    """A single timed lyric line."""

    time_ms: int
    text: str


# Leading timestamp of a lyric line: [mm:ss], [mm:ss.x], [mm:ss.xx],
# [mm:ss.xxx]. The fractional separator may be "." (common) or ":" (legacy).
TIMESTAMP_RE = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")

# The time of a word inside a line of an enhanced LRC document.
WORD_TIME_RE = re.compile(r"<(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?>")

# A whole-line metadata header such as [ti:Title]. The key must not start with
# a digit so bare timecodes ([00:12.34]) are never mistaken for metadata.
_METADATA_LINE_RE = re.compile(r"\[(?!\d)[^\]:]+:[^\]]*\]")


_MAX_LINES = 10_000
_MAX_LINE_LENGTH = 1000
# times in front of one line
_MAX_REPEATS = 100


def parse_lrc(raw: str) -> list[LrcLine]:
    """Parse an LRC document into timed lines sorted by ``time_ms``.

    Metadata headers, blank lines and lines without a leading timestamp are
    dropped. Multi-timestamp lines expand into one :class:`LrcLine` per
    timestamp, all sharing the same trailing text. What no song has — lines
    without end, a line repeated a thousand times — is cut off.
    """
    lines: list[LrcLine] = []
    for raw_line in raw.splitlines():
        if len(lines) >= _MAX_LINES:
            break
        line = raw_line.strip()
        if not line or _METADATA_LINE_RE.fullmatch(line):
            continue
        timestamps: list[int] = []
        position = 0
        while match := TIMESTAMP_RE.match(line, position):
            timestamps.append(timestamp_ms(match))
            position = match.end()
        if not timestamps:
            continue
        text = without_word_times(line[position:].strip())[:_MAX_LINE_LENGTH]
        lines.extend(
            LrcLine(time_ms=value, text=text) for value in timestamps[:_MAX_REPEATS]
        )
    lines.sort(key=lambda item: item.time_ms)
    return lines


def without_word_times(text: str) -> str:
    """A line without the ``<mm:ss.xx>`` marks of its words."""
    if WORD_TIME_RE.search(text) is None:
        return text
    return " ".join(WORD_TIME_RE.sub("", text).split())


def serialize_lrc(lines: list[LrcLine], meta: dict[str, str] | None = None) -> str:
    """Render timed lines plus optional metadata headers as an LRC document.

    Timestamps are emitted in canonical ``[mm:ss.xx]`` form followed by a
    single mandatory space before the left-stripped line text; a third
    fractional digit is appended only when the value is not a whole
    centisecond, so ``parse_lrc(serialize_lrc(x)) == x`` holds for any parsed
    input. Timecode-only (instrumental) lines carry no trailing space. Output
    uses ``\\n`` endings with a trailing newline; empty input yields an empty
    string.
    """
    parts = [f"[{key}:{value}]" for key, value in (meta or {}).items()]
    for line in lines:
        timestamp = format_timestamp(line.time_ms)
        text = line.text.lstrip()
        parts.append(f"{timestamp} {text}" if text else timestamp)
    if not parts:
        return ""
    return "\n".join(parts) + "\n"


def extract_timecodes(raw: str) -> list[int]:
    """Parse an LRC document and return the ordered ``time_ms`` sequence.

    Multi-timestamp lines expand into one entry per timestamp and instrumental
    (timecode-only) lines are included. The order matches :func:`parse_lrc`
    (sorted by ``time_ms``), so the result is index-aligned with
    :func:`strip_timecodes_to_numbered` for the same input.
    """
    return [line.time_ms for line in parse_lrc(raw)]


def strip_timecodes_to_numbered(raw: str) -> list[str]:
    """Parse an LRC document and return the text-only lines, order preserved.

    The result is index-aligned with :func:`extract_timecodes` for the same
    input: instrumental lines become empty strings and keep their position.
    The caller numbers the lines externally (``1. {text}`` per line) when
    building an LLM prompt.
    """
    return [line.text for line in parse_lrc(raw)]


def zip_timecodes_with_text_detailed(
    timecodes: list[int],
    translated_lines: list[str],
    original_lines: list[str],
    meta: dict[str, str] | None = None,
) -> tuple[str, int]:
    """Pair the original timecode sequence with translated lines and report.

    ``timecodes`` (length N) and ``original_lines`` describe the parsed source
    document (both produced by :func:`extract_timecodes` and
    :func:`strip_timecodes_to_numbered`); ``translated_lines`` (length M) is
    the LLM output and may differ in length. Pairing is deterministic and
    never raises on a count mismatch:

    - ``M == N``: ideal 1:1 zip.
    - ``M < N``: the first M lines are paired; the remaining ``N - M``
      timecodes fall back to the original text (warning logged with counts).
    - ``M > N``: the extra ``M - N`` translated lines are discarded (warning
      logged with counts).
    - A translated line left blank while the original line was non-empty falls
      back to the original text (warning logged); instrumental lines stay
      empty.

    Returns ``(serialized_lrc, backfilled_count)`` where ``backfilled_count``
    is the number of positions where the ORIGINAL text was used instead of a
    translation: dropped-line backfills with non-empty original text plus
    blanked-non-empty-line fallbacks. Positions whose original line is empty
    (instrumental gaps) are never counted — no translation was expected there.
    The resulting timed lines are serialized via :func:`serialize_lrc` with
    the given metadata headers.
    """
    total = len(timecodes)
    translated_count = len(translated_lines)
    if translated_count < total:
        logger.warning(
            "LLM dropped %d lines; backfilled from original",
            total - translated_count,
        )
    elif translated_count > total:
        logger.warning(
            "LLM returned %d extra lines; truncated",
            translated_count - total,
        )
    lines: list[LrcLine] = []
    backfilled = 0
    blanked = 0
    for index, time_ms in enumerate(timecodes):
        original = original_lines[index] if index < len(original_lines) else ""
        if index < translated_count:
            text = translated_lines[index]
            if not text.strip() and original.strip():
                text = original
                blanked += 1
                backfilled += 1
        else:
            text = original
            if original.strip():
                backfilled += 1
        lines.append(LrcLine(time_ms=time_ms, text=text))
    if blanked:
        logger.warning(
            "LLM blanked %d non-empty lines; restored original text", blanked
        )
    return serialize_lrc(lines, meta), backfilled


def timestamp_ms(match: re.Match[str]) -> int:
    """Convert a timestamp regex match to integer milliseconds."""
    minutes = int(match.group(1))
    seconds = int(match.group(2))
    fraction = match.group(3)
    if fraction is None:
        fraction_ms = 0
    elif len(fraction) == 1:
        fraction_ms = int(fraction) * 100
    elif len(fraction) == 2:
        fraction_ms = int(fraction) * 10
    else:
        fraction_ms = int(fraction)
    return minutes * 60_000 + seconds * 1_000 + fraction_ms


def format_timestamp(time_ms: int) -> str:
    """Format milliseconds as a canonical ``[mm:ss.xx]`` timestamp."""
    minutes, remainder = divmod(time_ms, 60_000)
    seconds, millis = divmod(remainder, 1_000)
    centiseconds, leftover = divmod(millis, 10)
    if leftover:
        return f"[{minutes:02d}:{seconds:02d}.{millis:03d}]"
    return f"[{minutes:02d}:{seconds:02d}.{centiseconds:02d}]"
