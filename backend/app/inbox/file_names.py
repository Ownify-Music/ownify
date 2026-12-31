"""What the names of files and folders say about the music in them.

``01 - Artist - Title.mp3``, ``1-05 Title.flac``, ``Artist - Album (1999)
[FLAC]/``, ``1999 - Album/``: the usual ways, read without looking at the
files. A name alone may be ambiguous (``99 Problems``, ``Song - Live``), so
the caller says what the other files of the folder are like.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.inbox.spelling import usable

_SEPARATOR = re.compile(r"\s+[-\u2013\u2014]\s+")
# "1-05 Title", "1.05 - Title": the disc and the number
_DISC_AND_NUMBER = re.compile(r"^(?P<disc>[1-9])\s?[-.]\s?(?P<number>\d{2})(?=\D)")
# "01 - Title", "01. Title", "01) Title", "[01] Title"
_NUMBER = re.compile(
    r"^[\[(]?(?P<number>\d{1,3})(?:\s*[-\u2013\u2014.)\]]+\s*|\s+)(?=\S)"
)
_ONLY_NUMBER = re.compile(r"^\d{1,3}$")
_DISC = re.compile(
    r"^(?:.*[\s(\[_-])?(?:cd|disc|disk|диск)[\s._-]*(?P<disc>\d{1,2})[)\]]?$",
    re.IGNORECASE,
)
_BRACKETS = re.compile(r"\[[^\]]*\]|\{[^}]*\}")
_ROUND = re.compile(r"\(([^)]*)\)")
_YEAR = re.compile(r"^(?:19|20)\d{2}(?:[.-]\d{1,2}){0,2}$")
_ABOUT_FILES = re.compile(
    r"\b(?:flac|mp3|aac|alac|ape|wav|ogg|opus|lossless|web(?:-?dl)?|vinyl|lp"
    r"|\d{2,4}\s?kbps?|v0|320|\d{2}[-/]\d{2,3}(?:\.\d)?)\b",
    re.IGNORECASE,
)
_YEAR_INSIDE = re.compile(r"(?:19|20)\d{2}")
# folders that sort files and name no music
_GENERIC = frozenset(
    [
        "music",
        "audio",
        "mp3",
        "flac",
        "lossless",
        "lossy",
        "import",
        "downloads",
        "download",
        "new",
        "albums",
        "artists",
        "singles",
        "tracks",
        "songs",
        "misc",
        "various",
        "other",
        "unsorted",
        "temp",
        "tmp",
        "музыка",
        "новое",
        "новая",
        "альбомы",
        "песни",
        "разное",
        "сборники",
        "исполнители",
        "треки",
    ]
)


@dataclass(frozen=True)
class NameGuess:
    """What a file name says; ``parts`` is what stood between the dashes."""

    parts: tuple[str, ...] = ()
    track_number: int | None = None
    disc_number: int | None = None


@dataclass(frozen=True)
class FolderGuess:
    """What a folder name says."""

    artist: str | None = None
    album: str | None = None
    # it had a year or an artist: a name somebody gave to a release
    deliberate: bool = False


def _spaced(name: str) -> str:
    """Underscores as spaces where the name has no spaces of its own."""
    return name if " " in name else name.replace("_", " ")


def starts_with_number(stem: str) -> bool:
    return _NUMBER.match(_spaced(stem)) is not None


def read_file_name(stem: str, *, numbered: bool = False) -> NameGuess:
    """Read a file name without its extension.

    ``numbered``: most files of the folder begin with a number, so
    ``10 Song`` is the tenth track. Otherwise a number followed by a space
    counts only with a leading zero.
    """
    rest = " ".join(_spaced(stem).split())
    number = disc = None
    match = _DISC_AND_NUMBER.match(rest)
    if match:
        disc, number = int(match["disc"]), int(match["number"])
        rest = rest[match.end() :].lstrip(" -\u2013\u2014.)")
    elif match := _NUMBER.match(rest):
        raw = match["number"]
        explicit = match.group().strip() != raw
        if explicit or raw.startswith("0") or numbered:
            number = int(raw)
            rest = rest[match.end() :]
            if len(raw) == 3 and raw[1:] != "00" and raw[0] != "0":
                disc, number = int(raw[0]), int(raw[1:])
    elif _ONLY_NUMBER.match(rest):
        return NameGuess(track_number=int(rest) or None)
    parts = [part.strip() for part in _SEPARATOR.split(rest) if part.strip()]
    if number is None and len(parts) > 1:
        # "Artist - 01 - Title", "Artist - Album - 01 - Title"
        inner = next(
            (i for i, part in enumerate(parts[:-1]) if i and _ONLY_NUMBER.match(part)),
            None,
        )
        if inner is not None:
            number = int(parts.pop(inner))
    return NameGuess(tuple(parts), number or None, disc)


def disc_of_folder(name: str) -> int | None:
    """The disc of ``CD1`` or ``Album (Disc 2)``."""
    match = _DISC.match(name.strip())
    return int(match["disc"]) or None if match else None


def is_only_a_disc(name: str) -> bool:
    """``CD1`` and ``Disc 2``, but not ``Album CD1``."""
    return (
        re.fullmatch(
            r"(?:cd|disc|disk|диск)[\s._-]*\d{1,2}", name.strip(), re.IGNORECASE
        )
        is not None
    )


def read_folder_name(name: str) -> FolderGuess:
    """Read the name of an album's folder."""
    text = _BRACKETS.sub(" ", _spaced(name))
    dated = False

    def without_notes(match: re.Match[str]) -> str:
        nonlocal dated
        inside = match.group(1)
        if _YEAR_INSIDE.search(inside):
            dated = True
            return " " if _YEAR.match(inside.strip()) else match.group()
        return " " if _ABOUT_FILES.search(inside) else match.group()

    text = _ROUND.sub(without_notes, text)
    parts = [part.strip(" .") for part in _SEPARATOR.split(text.strip())]
    kept = [part for part in parts if part and not _YEAR.match(part)]
    if not kept:  # the album "1984"
        kept = [part for part in parts if part]
    elif len(kept) < len(parts):
        dated = True
    kept = [part for part in kept if not _ABOUT_FILES.fullmatch(part)] or kept
    if not kept or (len(kept) == 1 and is_generic(kept[0])):
        return FolderGuess()
    if len(kept) == 1:
        return FolderGuess(album=usable(kept[0], title=True), deliberate=dated)
    return FolderGuess(
        artist=usable(kept[0]),
        album=usable(" - ".join(kept[1:]), title=True),
        deliberate=True,
    )


def is_generic(name: str) -> bool:
    """Whether the folder only sorts files (``Music``, ``New``)."""
    return name.strip().casefold() in _GENERIC
