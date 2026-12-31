"""The whole lyrics of a track for reading: lines with times and translations.

The pipeline writes one file per track, synced (``.ttml``) or plain
(``.txt``), in one language or with translations; an archive may bring an
``.lrc`` with ``Original / Translated`` lines. Here that file is taken apart
again; nothing is fetched, changed or cached.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import NamedTuple

from app.db.lyrics_statuses import LYRICS_PLAIN, LYRICS_SYNCED
from app.lyrics.lrc import parse_lrc
from app.lyrics.lyrics_files import as_text, is_bilingual, read_text_file
from app.lyrics.romanizer import BILINGUAL_SEPARATOR
from app.lyrics.ttml import is_ttml, parse_ttml

# far above any song: the file may be the user's own and anything at all
MAX_FILE_BYTES = 1024 * 1024
MAX_LINES = 2000
BOM = "\ufeff"


class LyricsLine(NamedTuple):
    """One line; without a time in plain lyrics, empty between verses."""

    time_ms: int | None
    text: str
    translation: str | None
    # the line, or the paragraph, of the file it stands on; one with several
    # times has several
    index: int


class ReadLyrics(NamedTuple):
    """The lines of a file and whether they have times."""

    kind: str
    lines: list[LyricsLine]
    # changes with every change of the file
    version: str
    # the file is clean UTF-8, so a line can be changed without harm
    editable: bool
    # its lines have translations
    bilingual: bool


def read_file(file_path: str | None, music_dir: Path) -> bytes | None:
    """The lyrics file, when it is below the music folder and not far too large."""
    if not file_path:
        return None
    path = Path(file_path)
    try:
        if not path.resolve().is_relative_to(music_dir.resolve()):
            return None
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_bytes()
    except OSError:
        return None


def version_of(data: bytes) -> str:
    """A short name of exactly this content."""
    return hashlib.sha256(data).hexdigest()[:16]


def read_lyrics(file_path: str | None, music_dir: Path) -> ReadLyrics | None:
    """The lyrics of a file below the music folder.

    ``None`` without a file, for one elsewhere, far too large or unreadable,
    and for one without a single word.
    """
    data = read_file(file_path, music_dir)
    if data is None:
        return None
    return read_content(data)


def read_content(data: bytes) -> ReadLyrics | None:
    """The lyrics of a file with this content."""
    content = data.decode("utf-8", errors="replace").removeprefix(BOM)
    if is_ttml(content):
        return _read_ttml(data, content)
    kind, found = _numbered(content)
    if not any(text for _, _, text in found):
        return None
    bilingual = is_bilingual(content)
    return ReadLyrics(
        kind,
        [
            LyricsLine(time_ms, *_halves(text, bilingual), index)
            for index, time_ms, text in found[:MAX_LINES]
        ],
        version_of(data),
        _is_utf8(data),
        bilingual,
    )


def _read_ttml(data: bytes, content: str) -> ReadLyrics | None:
    try:
        document = parse_ttml(content)
    except ValueError:
        return None
    lines = [
        LyricsLine(
            line.time_ms if document.timed else None,
            line.shown,
            line.translation,
            place,
        )
        for line, place in zip(document.lines, document.places, strict=True)
    ]
    if not any(line.text for line in lines):
        return None
    return ReadLyrics(
        LYRICS_SYNCED if document.timed else LYRICS_PLAIN,
        lines[:MAX_LINES],
        version_of(data),
        _is_utf8(data),
        document.bilingual,
    )


def _numbered(content: str) -> tuple[str, list[tuple[int, int | None, str]]]:
    """The kind and ``(line of the file, time, text)`` in the order of singing."""
    lines = content.splitlines()
    timed = [
        (index, line.time_ms, line.text)
        for index, raw in enumerate(lines)
        for line in parse_lrc(raw)
    ]
    if timed:
        timed.sort(key=lambda item: item[1])
        return LYRICS_SYNCED, [*timed]
    texts = [line.strip() for line in lines]
    words = [index for index, text in enumerate(texts) if text]
    if not words:
        return LYRICS_PLAIN, []
    return LYRICS_PLAIN, [
        (index, None, texts[index]) for index in range(words[0], words[-1] + 1)
    ]


def _is_utf8(data: bytes) -> bool:
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def _halves(text: str, bilingual: bool) -> tuple[str, str | None]:
    """The original and its translation; originals may contain the separator."""
    if not bilingual or BILINGUAL_SEPARATOR not in text:
        return text, None
    original, _, translation = text.rpartition(BILINGUAL_SEPARATOR)
    return original.strip(), translation.strip() or None


# A preview shorter than a single line carries no information at all.
MIN_PREVIEW_LINES = 1


def read_lyrics_preview(
    file_path: str | None,
    max_lines: int,
) -> tuple[str, bool] | None:
    """Read a track's lyrics file and cap it at ``max_lines`` non-empty lines.

    Args:
        file_path: The track's ``lyrics_file_path``; ``None`` when the track
            owns no lyrics file.
        max_lines: Upper bound on returned lines; values below one are
            clamped to a single line.

    Returns:
        ``(preview, truncated)`` where ``preview`` holds the leading non-empty
        lines joined by ``\\n``, synced ones as ``[mm:ss.xx] Original /
        Translated`` whatever the format of the file, and ``truncated`` is
        ``True`` when more non-empty lines follow. ``None`` when no path is
        recorded or the file cannot be read — the caller reports it as
        "no lyrics file for this track".
    """
    if not file_path:
        return None
    content = read_text_file(file_path)
    if content is None:
        return None
    lines = [line for line in as_text(content).splitlines() if line.strip()]
    cap = max(MIN_PREVIEW_LINES, max_lines)
    return "\n".join(lines[:cap]), len(lines) > cap
