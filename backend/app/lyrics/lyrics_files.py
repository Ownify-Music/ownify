"""The lyrics files of a track: their kinds, reading and writing them."""

from __future__ import annotations

import contextlib
import os
import tempfile

from app.lyrics.lrc import parse_lrc
from app.lyrics.romanizer import BILINGUAL_SEPARATOR
from app.lyrics.ttml import is_ttml, parse_ttml
from app.lyrics.word_lyrics import lines_only

SYNCED_SUFFIX = ".ttml"
PLAIN_SUFFIX = ".txt"
# what archives bring and earlier versions wrote
LRC_SUFFIX = ".lrc"

_FILE_MODE = 0o666


def _read_umask() -> int:
    """The process umask (read once at import: setting it is process-wide)."""
    mask = os.umask(0)
    os.umask(mask)
    return mask


_UMASK = _read_umask()


def write_atomic(path: str, data: bytes) -> None:
    """Put ``data`` in the place of the file ``path`` (blocking)."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory or None, prefix=".lyrics-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        # mkstemp creates 0600; lyrics are readable like the audio files
        os.chmod(tmp, _FILE_MODE & ~_UMASK)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def read_text_file(path: str) -> str | None:
    """Return the current file content, or ``None`` when unreadable."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


def as_text(content: str) -> str:
    """Lyrics as a person reads them: ``[mm:ss.xx] Original / Translated``.

    Only TTML changes; one that is broken stays as it is.
    """
    if not is_ttml(content):
        return content
    try:
        document = parse_ttml(content)
    except ValueError:
        return content
    if document.timed:
        return lines_only(document.lines)
    return "".join(f"{line.text}\n" for line in document.lines)


def is_bilingual(text: str) -> bool:
    """Whether the lyrics have translations: most lines ``Original / Translated``."""
    if is_ttml(text):
        try:
            return parse_ttml(text).bilingual
        except ValueError:
            return False
    timed = [line.text for line in parse_lrc(text)]
    lines = [line for line in (timed or text.splitlines()) if line.strip()]
    if not lines:
        return False
    paired = sum(1 for line in lines if BILINGUAL_SEPARATOR in line)
    return paired * 2 > len(lines)
