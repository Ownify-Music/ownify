"""The lyrics file beside a track whose beginning came or went."""

from __future__ import annotations

import logging
from pathlib import Path

from app.lyrics.lrc_shift import shift_lrc
from app.lyrics.lyrics_files import LRC_SUFFIX, SYNCED_SUFFIX, write_atomic
from app.lyrics.ttml import is_ttml, shift_ttml
from app.lyrics.word_files import CHANGING, WORDS_SUFFIX, copy_to_instrumental

logger = logging.getLogger(__name__)


def move_lyrics(audio: Path, start_ms: int, length_ms: int | None = None) -> bool:
    """Move the times of the lyrics beside ``audio``; whether they changed.

    Blocking. A file that cannot be read or written stays as it is: the music
    has been cut already, and a missing line is no reason to fail.
    """
    with CHANGING:
        moved = [
            _move(audio.with_suffix(suffix), start_ms, length_ms)
            for suffix in (SYNCED_SUFFIX, LRC_SUFFIX, WORDS_SUFFIX)
        ]
        copy_to_instrumental(audio)
    return any(moved)


def _move(path: Path, start_ms: int, length_ms: int | None) -> bool:
    try:
        data = path.read_bytes()
        content = data.decode("utf-8")
        shift = shift_ttml if is_ttml(content) else shift_lrc
        moved = shift(content, start_ms, length_ms).encode("utf-8")
        if moved == data:
            return False
        write_atomic(str(path), moved)
    except FileNotFoundError:
        return False
    except (OSError, ValueError) as error:
        logger.warning("the times of %s were not moved: %s", path.name, error)
        return False
    return True
