"""One album under the titles of its editions.

``Nevermind``, ``Nevermind (Deluxe Edition)`` and ``Nevermind - Remastered
2011`` are one album. :func:`edition_title` removes what only names the
edition; words that make another recording (live, demo, acoustic, «Taylor's
Version») stay, so such an album is never taken for the original.
"""

from __future__ import annotations

import re

from app.library.names import fold, names_match

# a part made only of these words names an edition …
_STRONG = frozenset(
    [
        "deluxe",
        "edition",
        "remaster",
        "remastered",
        "remasters",
        "reissue",
        "reissued",
        "anniversary",
        "expanded",
        "extended",
        "bonus",
        "special",
        "limited",
        "collector",
        "collectors",
        "edit",
        "делюкс",
        "издание",
        "ремастер",
        "ремастеринг",
        "переиздание",
        "юбилейное",
        "расширенное",
        "расширенная",
        "специальное",
        "лимитированное",
        "коллекционное",
        "подарочное",
        "бонус",
    ]
)
# … together with these, which mean nothing alone
_WEAK = frozenset(
    [
        "the",
        "a",
        "an",
        "of",
        "to",
        "and",
        "with",
        "for",
        "in",
        "s",
        "super",
        "complete",
        "definitive",
        "ultimate",
        "legacy",
        "standard",
        "original",
        "new",
        "digital",
        "international",
        "japanese",
        "japan",
        "european",
        "uk",
        "us",
        "platinum",
        "gold",
        "mono",
        "stereo",
        "explicit",
        "clean",
        "version",
        "album",
        "track",
        "tracks",
        "disc",
        "discs",
        "disk",
        "cd",
        "cds",
        "lp",
        "vinyl",
        "year",
        "years",
        "mix",
        "с",
        "и",
        "в",
        "к",
        "на",
        "год",
        "года",
        "лет",
        "версия",
        "трек",
        "треки",
        "треками",
        "диск",
        "диска",
        "полное",
        "полная",
        "цифровое",
        "новое",
    ]
)
_BRACKETED = re.compile(r"\s*[(\[]([^()\[\]]*)[)\]]")
_SUFFIX = re.compile(r"\s+[-–—:]\s+([^-–—:]+)$|:\s+([^:]+)$")
_NUMBER = re.compile(r"\d{1,4}(?:st|nd|rd|th|й|я|е|летие)?")
_YEAR = re.compile(r"(?:19|20)\d\d")
_RELEASE_TYPE = re.compile(r"(?:\s+[-–—]\s+|\s*[(\[])(?:single|e\.?p\.?)[)\]]?$", re.I)


def _names_edition(part: str) -> bool:
    words = fold(part).split()
    if not words:
        return True
    if len(words) == 1 and _YEAR.fullmatch(words[0]):
        return True
    known = all(w in _STRONG or w in _WEAK or _NUMBER.fullmatch(w) for w in words)
    return known and any(w in _STRONG for w in words)


def _without_trailing_words(title: str) -> str:
    """``Album Deluxe Edition`` → ``Album``: the longest such tail goes."""
    words = title.split()
    for start in range(1, len(words)):
        tail = words[start:]
        if fold(tail[0]) in _STRONG | {"super"} and _names_edition(" ".join(tail)):
            return " ".join(words[:start])
        if (
            _NUMBER.fullmatch(fold(tail[0]))
            and len(tail) > 1
            and fold(tail[1]) in _STRONG
            and _names_edition(" ".join(tail))
        ):
            return " ".join(words[:start])
    return title


def edition_title(title: str) -> str:
    """The album's title without the words that only name its edition."""
    if _names_edition(title):
        return title.strip()
    kept = _BRACKETED.sub(
        lambda part: "" if _names_edition(part.group(1)) else part.group(0), title
    ).strip()
    while (suffix := _SUFFIX.search(kept)) and _names_edition(
        suffix.group(1) or suffix.group(2)
    ):
        kept = kept[: suffix.start()].strip()
    kept = _without_trailing_words(kept)
    return kept if fold(kept) else title.strip()


def edition_key(title: str) -> str:
    """Equal for the editions of one album."""
    return fold(edition_title(title))


def release_title(title: str) -> str:
    """:func:`edition_title` without a shop's ``- Single`` / ``- EP``."""
    return edition_title(_RELEASE_TYPE.sub("", title.strip()) or title)


def same_release(left: str, right: str) -> bool:
    """Whether two titles name one release, maybe as different editions."""
    return names_match(release_title(left), release_title(right))
