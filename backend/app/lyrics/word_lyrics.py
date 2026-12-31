"""Lyrics whose words have times of their own (enhanced LRC, ``.elrc``).

A sung line is ``[00:12.00]<00:12.00>All <00:12.40>night<00:13.10>``: a time
before every word, and after the last one the end of it. A second line with
the same time stands under it: a translation, a reading, or both. This is how
word times come from providers and archives; Ownify keeps them as
:mod:`~app.lyrics.ttml`.

What a lyrics text says counts: :func:`fitted` makes word lyrics say it, too.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

from app.db.lyrics_statuses import LYRICS_SYNCED
from app.lyrics.lrc import (
    TIMESTAMP_RE,
    WORD_TIME_RE,
    LrcLine,
    format_timestamp,
    serialize_lrc,
    timestamp_ms,
)
from app.lyrics.romanizer import BILINGUAL_SEPARATOR, detect_cjk_script, romanize
from app.lyrics.word_lines import (
    Word,
    WordLine,
    have_readings,
    letters,
    parted,
    respread,
    same_words,
)

if TYPE_CHECKING:
    from app.lyrics.lyrics_reader import LyricsLine, ReadLyrics

# how long a last word sounds whose end nobody wrote down
_LAST_WORD_MS = 1000
# times in front of one line
_MAX_REPEATS = 100
# and a line nobody timed, after the last one with a time
_UNTIMED_LINE_MS = 3000
# two romanizations of the same signs agree at least so far
_LEAST_ALIKE = 0.6

# ─── The format ───────────────────────────────────────────────────────────────


def has_word_times(content: str) -> bool:
    """Whether a lyrics document has times of words."""
    return WORD_TIME_RE.search(content) is not None


def parse_words(content: str) -> list[WordLine]:
    """The lines of an enhanced LRC document in the order of singing."""
    raw: list[tuple[int, str]] = []
    for line in content.splitlines():
        line = line.strip().removeprefix("\ufeff")
        times: list[int] = []
        while match := TIMESTAMP_RE.match(line):
            times.append(timestamp_ms(match))
            line = line[match.end() :].lstrip()
        if has_word_times(line):
            # the times of the words belong to the first one
            times = times[:1]
        raw.extend((time, line) for time in times[:_MAX_REPEATS])
    raw.sort(key=lambda item: item[0])
    later = _later_times([time for time, _ in raw])
    lines: list[WordLine] = []
    for index, (time, body) in enumerate(raw):
        last = lines[-1] if lines else None
        if has_word_times(body):
            words = _words_of(body, later[index])
            lines.append(WordLine(time, _text_of(words), words))
        elif last is None or last.time_ms != time or last.second or not last.text:
            lines.append(WordLine(time, body))
        elif body:
            lines[-1] = _with_second(last, body)
    return lines


def _with_second(line: WordLine, second: str) -> WordLine:
    """A line and what stands under it: ``reading / translation`` or one of them."""
    if detect_cjk_script(line.text):
        reading, separator, translation = second.partition(BILINGUAL_SEPARATOR)
        if separator and _is_latin(reading):
            return replace(line, reading=reading, translation=translation)
    return replace(line, translation=second)


def with_readings(lines: Iterable[WordLine]) -> list[WordLine]:
    """Tell a reading that stands alone under its line from a translation.

    Blocks: the first Japanese line loads a dictionary.
    """
    return [
        replace(line, reading=line.translation, translation=None)
        if line.translation and not line.reading and _is_reading(line)
        else line
        for line in lines
    ]


def _is_latin(text: str) -> bool:
    return all(sign < "\u0250" for sign in text if sign.isalpha())


def _is_reading(line: WordLine) -> bool:
    script, second = detect_cjk_script(line.text), line.translation or ""
    if script is None or not _is_latin(second):
        return False
    read = romanize(line.text, script)
    if not read:
        return False
    alike = SequenceMatcher(None, letters(read), letters(second), autojunk=False)
    return alike.ratio() >= _LEAST_ALIKE


def _later_times(times: list[int]) -> list[int | None]:
    """For each of the sorted times the next one that differs."""
    later: list[int | None] = [None] * len(times)
    for index in range(len(times) - 2, -1, -1):
        following = times[index + 1]
        later[index] = following if following > times[index] else later[index + 1]
    return later


def _words_of(body: str, next_line: int | None) -> tuple[Word, ...]:
    marks = list(WORD_TIME_RE.finditer(body))
    words: list[Word] = []
    for index, mark in enumerate(marks):
        start = timestamp_ms(mark)
        after = marks[index + 1] if index + 1 < len(marks) else None
        text = body[mark.end() : after.start() if after else len(body)]
        if text[:1].isspace() and words and not words[-1].text.endswith(" "):
            # a space belongs to the word before it
            words[-1] = replace(words[-1], text=words[-1].text + " ")
        text = text.lstrip()
        if not text:
            continue
        end = timestamp_ms(after) if after else start + _LAST_WORD_MS
        if after is None and next_line is not None:
            end = min(end, next_line)
        words.append(Word(start, max(start, end), text))
    return tuple(words)


def _text_of(words: Iterable[Word]) -> str:
    return " ".join("".join(word.text for word in words).split())


def serialize_words(lines: Iterable[WordLine]) -> str:
    """The document of these lines, as players read it."""
    return "".join(f"{line}\n" for entry in lines for line in _written(entry))


def _written(line: WordLine) -> Iterator[str]:
    stamp = format_timestamp(line.time_ms)
    if line.words:
        at = line.time_ms
        parts = [stamp]
        for word in line.words:
            # never before the line, never backwards
            at = max(at, word.start_ms)
            parts.append(f"{_mark(at)}{word.text}")
        last = max(at, line.words[-1].end_ms)
        yield "".join(parts).rstrip() + _mark(last)
    else:
        yield f"{stamp}{line.text}"
    if line.second:
        yield f"{stamp}{line.second}"


def _mark(time_ms: int) -> str:
    return f"<{format_timestamp(round(time_ms / 10) * 10)[1:-1]}>"


def lines_only(lines: Iterable[WordLine]) -> str:
    """The same lyrics as an ordinary LRC document."""
    return serialize_lrc(
        [
            LrcLine(
                line.time_ms,
                f"{line.shown}{BILINGUAL_SEPARATOR}{line.translation}"
                if line.translation
                else line.shown,
            )
            for line in lines
        ]
    )


# ─── Keeping up with the lyrics file ──────────────────────────────────────────


@dataclass(frozen=True)
class Fitted:
    """Word lyrics that say what the lyrics file says."""

    lines: list[WordLine]
    # the file has the original on it, not only a translation
    original: bool


def fitted(lines: Sequence[WordLine], shown: ReadLyrics) -> Fitted | None:
    """``lines`` with the texts of the lyrics file; ``None`` if they do not fit.

    A line somebody corrected keeps its times: word by word when the number
    of words is the same, else spread over the line by the length of the
    words.
    """
    pairs = (
        _by_time(lines, shown.lines)
        if shown.kind == LYRICS_SYNCED
        else _by_text(lines, shown.lines)
    )
    split = splitter(shown)
    sung = [(timed, line) for line, timed in pairs if timed and timed.words]
    if not sung:
        return None
    same = sum(same_words(timed.text, split(line.text)[0]) for timed, line in sung)
    if same * 2 >= len(sung):
        return Fitted([*_with_original(pairs, split)], original=True)
    timed_lines = sum(1 for line in lines if line.words)
    if not shown.bilingual and len(sung) * 2 >= timed_lines:
        return Fitted([*_with_translation(pairs)], original=False)
    return None


type Pair = tuple[LyricsLine, WordLine | None]
type Splitter = Callable[[str], tuple[str, str | None]]


def splitter(shown: ReadLyrics) -> Splitter:
    """How the lines of this text are told apart from their readings."""
    if have_readings(line.text for line in shown.lines):
        return parted
    return lambda text: (text, None)


def lines_of(shown: ReadLyrics) -> list[WordLine]:
    """The lines of synced lyrics; no word has a time."""
    split = splitter(shown)
    return [
        WordLine(line.time_ms, text, (), line.translation, reading)
        for line in shown.lines
        if line.time_ms is not None
        for text, reading in (split(line.text),)
    ]


def _by_time(lines: Sequence[WordLine], shown: Sequence[LyricsLine]) -> list[Pair]:
    at: dict[int, deque[WordLine]] = {}
    for line in lines:
        at.setdefault(line.time_ms, deque()).append(line)
    pairs: list[Pair] = []
    for line in shown:
        found = at.get(line.time_ms or 0) if line.text else None
        pairs.append((line, found.popleft() if found else None))
    return pairs


def _by_text(lines: Sequence[WordLine], shown: Sequence[LyricsLine]) -> list[Pair]:
    texts = [line for line in shown if line.text]
    matcher = SequenceMatcher(
        None,
        [letters(line.text) for line in lines],
        [letters(parted(line.text)[0]) for line in texts],
        autojunk=False,
    )
    pairs: list[Pair] = []
    for kind, first, last, start, end in matcher.get_opcodes():
        if kind in ("equal", "replace") and last - first == end - start:
            pairs.extend(zip(texts[start:end], lines[first:last], strict=True))
        else:
            pairs.extend((line, None) for line in texts[start:end])
    return [*_placed(pairs)]


def _placed(pairs: Sequence[Pair]) -> Iterator[Pair]:
    """Give the lines nobody timed a place between those that have a time."""
    waiting: list[LyricsLine] = []
    over = 0
    for line, timed in pairs:
        if timed is None:
            # ``[Chorus]`` is not sung
            if not (line.text.startswith("[") and line.text.endswith("]")):
                waiting.append(line)
            continue
        yield from _between(waiting, over, timed.time_ms)
        waiting = []
        yield line, timed
        over = max(over, timed.words[-1].end_ms if timed.words else timed.time_ms)
    yield from _between(waiting, over, over + _UNTIMED_LINE_MS * len(waiting))


def _between(lines: Sequence[LyricsLine], start: int, end: int) -> Iterator[Pair]:
    step = max(0, end - start) // max(1, len(lines))
    for number, line in enumerate(lines):
        yield line._replace(time_ms=min(start, end) + step * number), None


def _with_original(pairs: Iterable[Pair], split: Splitter) -> Iterator[WordLine]:
    for line, timed in pairs:
        text, reading = split(line.text)
        if timed is None:
            if line.time_ms is not None:
                yield WordLine(line.time_ms, text, (), line.translation, reading)
            continue
        same = same_words(timed.text, text)
        words = timed.words if same else respread(timed.words, text)
        yield WordLine(timed.time_ms, text, words, line.translation, reading)


def _with_translation(pairs: Iterable[Pair]) -> Iterator[WordLine]:
    for line, timed in pairs:
        if timed is not None:
            differs = line.text and not same_words(line.text, timed.text)
            yield replace(
                timed, translation=line.text if differs else None, reading=None
            )
        elif line.time_ms is not None:
            yield WordLine(line.time_ms, line.text)
