"""Lines of lyrics as pieces that are lit up one after another."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import NamedTuple

BLANK = 0
SPACE = 4

# scripts written without spaces are sung, and lit up, sign by sign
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
_PIECE = re.compile(rf"{_LEADING}?{_SIGN}{_ATTACHED}*[^\w\s]*\s*|(?:(?!{_SIGN})\S)+\s*")
# "[Chorus]" is not sung
_HEADING = re.compile(r"\s*[\[【].*[\]】]\s*")
_APOSTROPHES = str.maketrans("’‘ʼ`´", "'''''")


class Line(NamedTuple):
    """A sung line; in plain lyrics nobody knows when."""

    time_ms: int | None
    pieces: list[str]


def lines_of(lyrics: Iterable[Mapping[str, object]]) -> list[Line]:
    """The lines the backend sent, without what nobody sings."""
    found = []
    for line in lyrics:
        text = " ".join(str(line["text"]).split())
        pieces = [] if _HEADING.fullmatch(text) else _PIECE.findall(text)
        if pieces:
            time = line.get("time_ms")
            found.append(Line(time if isinstance(time, int) else None, pieces))
    return found


def read_tokens(path: Path) -> dict[str, int]:
    """Character → its number in the output of the word model."""
    tokens: dict[str, int] = {}
    for entry in path.read_text(encoding="utf-8").split("\n"):
        sign, _, number = entry.rpartition(" ")
        if number and sign:
            tokens.setdefault(sign, int(number))
    return tokens


def letters_of(piece: str, tokens: Mapping[str, int]) -> list[int]:
    """The letters of a piece the model knows."""
    text = unicodedata.normalize("NFC", piece.lower()).translate(_APOSTROPHES)
    return [tokens[sign] for sign in text if not sign.isspace() and sign in tokens]
