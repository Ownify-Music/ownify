"""The lines of a song: their words, their reading and their translation.

What every lyrics format of Ownify is read into and written from. Pure.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace

from app.lyrics.romanizer import BILINGUAL_SEPARATOR, detect_cjk_script

# scripts written without spaces: sung, and lit up, sign by sign
_SIGN = (
    r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
    r"\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff]"
)
# what belongs to the sign before it: small kana, the long mark, vowel signs
_ATTACHED = (
    r"[\u3041\u3043\u3045\u3047\u3049\u3083\u3085\u3087\u308e"
    r"\u30a1\u30a3\u30a5\u30a7\u30a9\u30e3\u30e5\u30e7\u30ee\u30fc"
    r"\u0e30-\u0e3a\u0e45\u0e47-\u0e4e\u0eb0-\u0ebc\u0ec8-\u0ecd"
    r"\u102b-\u103e\u17b6-\u17d3\u0300-\u036f]"
)
# Thai and Lao write some vowels before the sign they are sung after
_LEADING = r"[\u0e40-\u0e44\u0ec0-\u0ec4]"
_PIECE_RE = re.compile(
    rf"{_LEADING}?{_SIGN}{_ATTACHED}*[^\w\s]*\s*|(?:(?!{_SIGN})\S)+\s*"
)


@dataclass(frozen=True)
class Word:
    """A word, or a sign, with the space after it."""

    start_ms: int
    end_ms: int
    text: str


@dataclass(frozen=True)
class WordLine:
    """A line; without ``words`` only the line itself has a time."""

    time_ms: int
    text: str
    words: tuple[Word, ...] = ()
    translation: str | None = None
    # how signs are read: ``yoru`` of ``夜``
    reading: str | None = None
    # when the line is over, where a file says so
    end_ms: int | None = None

    @property
    def second(self) -> str | None:
        """What stands under the line."""
        return (
            BILINGUAL_SEPARATOR.join(filter(None, (self.reading, self.translation)))
            or None
        )

    @property
    def shown(self) -> str:
        """The line with its reading in brackets."""
        return f"{self.text} ({self.reading})" if self.reading else self.text


def pieces_of(text: str) -> list[str]:
    """The parts of a line that are lit up one after another."""
    return _PIECE_RE.findall(" ".join(text.split()))


def parted(text: str) -> tuple[str, str | None]:
    """A line and the reading in brackets the pipeline put behind it."""
    start = _last_brackets(text)
    if start is not None:
        signs, reading = text[:start].rstrip(), text[start + 1 : -1]
        if detect_cjk_script(signs) and reading and not detect_cjk_script(reading):
            return signs, reading
    return text, None


def _last_brackets(text: str) -> int | None:
    """Where the brackets begin that end the line; those inside belong to them."""
    if not text.endswith(")"):
        return None
    depth = 0
    for index in range(len(text) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(text[index], 0)
        if depth == 0:
            return index if index > 1 and text[index - 1] == " " else None
    return None


def have_readings(texts: Iterable[str]) -> bool:
    """Whether the lines with signs carry readings: one alone may be sung so."""
    signs = [text for text in texts if detect_cjk_script(text)]
    return sum(parted(text)[1] is not None for text in signs) * 2 > len(signs)


def letters(text: str) -> str:
    """What is compared of a line."""
    return "".join(sign for sign in text.casefold() if sign.isalnum()) or text.strip()


def same_words(one: str, other: str) -> bool:
    """Whether two lines are sung the same."""
    return letters(one) == letters(other)


def respread(words: tuple[Word, ...], text: str) -> tuple[Word, ...]:
    """The times of ``words`` for a corrected line.

    Word by word when the number of words is the same, else spread over the
    line by the length of the words.
    """
    pieces = pieces_of(text)
    if not words or not pieces:
        return ()
    if len(pieces) == len(words):
        return tuple(
            replace(word, text=piece) for word, piece in zip(words, pieces, strict=True)
        )
    start, end = words[0].start_ms, words[-1].end_ms
    lengths = [max(1, len(piece.strip())) for piece in pieces]
    total, before, spread = sum(lengths), 0, []
    for piece, length in zip(pieces, lengths, strict=True):
        spread.append(
            Word(
                start + (end - start) * before // total,
                start + (end - start) * (before + length) // total,
                piece,
            )
        )
        before += length
    return tuple(spread)
