"""Lines of lyrics that are sung again: one original, one translation.

A chorus comes back several times, and a model may translate it anew every
time. All functions are pure.
"""

from __future__ import annotations

import unicodedata
from collections import defaultdict
from collections.abc import Sequence

from app.lyrics.romanizer import BILINGUAL_SEPARATOR


def folded(text: str) -> str:
    """The comparable form of words: case, ``ё`` and kinds of quotes do not count."""
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join(text.replace("ё", "е").replace("’", "'").split())


def line_key(line: str) -> str:
    """A folded line without the commas and dots at its end; a question stays one."""
    return folded(line).rstrip(" ,.;…、。，")


def same_translations(originals: Sequence[str], translations: list[str]) -> list[str]:
    """``translations`` with one for every line that has the same original.

    The most frequent wins, of equals the first one; an empty one has no
    vote. Lists of different lengths are left alone.
    """
    if len(originals) != len(translations):
        return translations
    votes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    keys = [line_key(original) for original in originals]
    for key, translation in zip(keys, translations, strict=True):
        if key and translation.strip():
            votes[key][translation] += 1
    winners = {key: max(found, key=found.__getitem__) for key, found in votes.items()}
    return [
        winners.get(key, translation)
        for key, translation in zip(keys, translations, strict=True)
    ]


def agree_on_repeated_lines(
    originals: list[str], lines: list[str], *, bilingual: bool
) -> list[str]:
    """One translation for all lines with the same original.

    In bilingual lines only the translated half is compared and replaced; a
    line without its separator is left alone, one the model skipped gets the
    translation its twins have.
    """
    if not bilingual:
        return same_translations(originals, lines)
    if len(originals) != len(lines):
        return lines
    halves = [line.rpartition(BILINGUAL_SEPARATOR) for line in lines]
    agreed = same_translations(
        originals,
        [translation if separator else "" for _, separator, translation in halves],
    )
    return [
        f"{half if separator else original}{BILINGUAL_SEPARATOR}{translation}"
        if translation and (separator or not line)
        else line
        for original, line, (half, separator, _), translation in zip(
            originals, lines, halves, agreed, strict=True
        )
    ]
