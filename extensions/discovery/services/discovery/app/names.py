"""Whether two names mean one track, written the way catalogs write them.

Catalogs spell a Cyrillic name in either script (``Кино`` / ``Kino``), so names
in different scripts are compared by a rough common form. A live take, a remix
or a karaoke version is another recording than the song itself.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_CLOSE = 0.92
_NOT_WORD = re.compile(r"[\W_]+")
_GUESTS = re.compile(
    r"\s*(?:[(\[]\s*(?:feat|ft|featuring|with)\b[^)\]]*[)\]]"
    r"|\b(?:feat|ft|featuring)\b\.?.*$)",
    re.IGNORECASE,
)
_SEVERAL = re.compile(r"\s*(?:,|;|&|\s/\s|\s[xх]\s).*$", re.IGNORECASE)
# a part in brackets or after a dash that ends a title
_PART = re.compile(r"\s*[(\[]([^)\]]*)[)\]]|\s+[-–—]\s+(.*)$")
_VERSIONS = {
    "live": r"live|unplugged|concert|концерт\w*|живое|лайв",
    "remix": r"\w*mix|rework|ремикс|микс",
    "cover": r"cover|tribute|made famous|originally performed|кавер",
    "karaoke": r"karaoke|instrumental|backing|караоке|инструментал\w*|минус",
    "acoustic": r"acoustic|piano version|stripped|акустик\w*|акустическ\w*",
    "demo": r"demo|rehearsal|демо",
    "edit": r"sped up|slowed|nightcore|8d",
}
_VERSION = {name: re.compile(rf"\b(?:{p})\b", re.I) for name, p in _VERSIONS.items()}
# the mix a track is known by is the track itself
_ORIGINAL = re.compile(
    r"\b(?:original|album|single|stereo|mono)\s+(?:mix|version)\b", re.I
)

_CYRILLIC = re.compile(r"[а-яё]")
_LETTERS = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
        [
            "a",
            "b",
            "v",
            "g",
            "d",
            "e",
            "e",
            "j",
            "z",
            "i",
            "i",
            "k",
            "l",
            "m",
            "n",
            "o",
            "p",
            "r",
            "s",
            "t",
            "u",
            "f",
            "h",
            "c",
            "4",
            "6",
            "6",
            "",
            "i",
            "",
            "e",
            "u",
            "a",
        ],
        strict=True,
    )
)
# й of the end of a syllable: Utekaj, Andrej
_SHORT_I = re.compile(r"(?<=[aeiou])j(?![aeiou])")
_SOUNDS = (
    ("shch", "6"), ("sch", "6"), ("sh", "6"), ("ch", "4"), ("zh", "j"),
    ("kh", "h"), ("ts", "c"), ("yu", "u"), ("ju", "u"), ("iu", "u"),
    ("ya", "a"), ("ja", "a"), ("ia", "a"), ("yo", "e"), ("yi", "i"),
    ("iy", "i"), ("ii", "i"), ("y", "i"), ("w", "v"),
)  # fmt: skip


def fold(name: str) -> str:
    """Lower case, without accents and punctuation; the letter й stays."""
    letters = "".join(
        ch
        if ch in "йЙ"
        else "".join(
            c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c)
        )
        for ch in unicodedata.normalize("NFC", name)
    )
    folded = _NOT_WORD.sub(" ", letters.casefold().replace("&", " and ")).strip()
    return folded.removeprefix("the ")


def _sounds(folded: str) -> str:
    """A rough form that is the same in both scripts."""
    if _CYRILLIC.search(folded):
        folded = "".join(_LETTERS.get(ch, ch) for ch in folded)
        return folded.replace("ii", "i")
    folded = _SHORT_I.sub("i", folded)
    for written, sound in _SOUNDS:
        folded = folded.replace(written, sound)
    return folded


def _same(left: str, right: str) -> bool:
    left, right = fold(left), fold(right)
    if not left or not right:
        return False
    if left == right:
        return True
    if bool(_CYRILLIC.search(left)) == bool(_CYRILLIC.search(right)):
        return False
    return _sounds(left) == _sounds(right)


def same_artist(left: str, right: str) -> bool:
    """One artist: the same name, nearly so, or the same first of several."""
    pairs = [(left, right), (_first(left), _first(right))]
    return any(_same(a, b) or _close(fold(a), fold(b)) for a, b in pairs)


def _first(name: str) -> str:
    return _SEVERAL.sub("", _GUESTS.sub("", name)) or name


def _close(left: str, right: str) -> bool:
    return (
        min(len(left), len(right)) >= 4
        and SequenceMatcher(None, left, right).ratio() >= _CLOSE
    )


def versions(title: str) -> frozenset[str]:
    """What a title says about being another recording: ``live``, ``remix``…"""
    parts = " ".join(a or b or "" for a, b in _PART.findall(title))
    parts = _ORIGINAL.sub("", parts)
    return frozenset(name for name, found in _VERSION.items() if found.search(parts))


def same_title(left: str, right: str) -> bool:
    """One song in one version; guests and editions do not count."""
    if versions(left) != versions(right):
        return False
    left, right = _GUESTS.sub("", left), _GUESTS.sub("", right)
    return _same(left, right) or _same(_PART.sub("", left), _PART.sub("", right))


def key(artist: str, title: str) -> tuple[str, str]:
    """What a track is recognized by within one selection."""
    plain = _PART.sub("", _GUESTS.sub("", title)) or title
    return _sounds(fold(_first(artist))), _sounds(fold(plain))
