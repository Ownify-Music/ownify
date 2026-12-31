"""Move the times of a lyrics file after something was cut off a song.

Only times change: headers, texts, spaces and line ends stay as they are.
"""

from __future__ import annotations

import re

from app.lyrics.lrc import (
    TIMESTAMP_RE,
    WORD_TIME_RE,
    format_timestamp,
    timestamp_ms,
)

# a line that begins this shortly before the cut is still heard after it
GRACE_MS = 1000

_LINE_TIMES_RE = re.compile(rf"\s*(?:{TIMESTAMP_RE.pattern}\s*)+")
# the length of the whole song, wrong from now on
_LENGTH_RE = re.compile(r"\s*\[length:[^\]]*\]\s*", re.I)


def shift_lrc(text: str, start_ms: int, length_ms: int | None = None) -> str:
    """``text`` for a song without its first ``start_ms``, ``length_ms`` long.

    Lines outside the song go; one that begins up to :data:`GRACE_MS` before
    it moves to its beginning. A negative ``start_ms`` moves the lines back.
    Text without times comes back as it is.
    """
    if TIMESTAMP_RE.search(text) is None:
        return text
    kept = (_shift_line(line, start_ms, length_ms) for line in text.splitlines(True))
    return "".join(line for line in kept if line is not None)


def _shift_line(line: str, start_ms: int, length_ms: int | None) -> str | None:
    if _LENGTH_RE.fullmatch(line):
        return None
    times = _LINE_TIMES_RE.match(line.lstrip("\ufeff"))
    if times is None:
        return line
    mark = "\ufeff" if line.startswith("\ufeff") else ""
    moved = [
        time
        for match in TIMESTAMP_RE.finditer(times.group(0))
        if (time := _moved(timestamp_ms(match), start_ms, length_ms)) is not None
    ]
    if not moved:
        return None
    # what follows the last time keeps its own space
    prefix = times.group(0)
    space = prefix[len(prefix.rstrip()) :]
    rest = line[len(mark) + len(prefix) :]
    rest = WORD_TIME_RE.sub(lambda match: _word_time(match, start_ms), rest)
    return mark + "".join(format_timestamp(time) for time in moved) + space + rest


def _moved(time_ms: int, start_ms: int, length_ms: int | None) -> int | None:
    time = time_ms - start_ms
    if time < -GRACE_MS or (length_ms is not None and time >= length_ms):
        return None
    return max(0, time)


def _word_time(match: re.Match[str], start_ms: int) -> str:
    time = max(0, timestamp_ms(match) - start_ms)
    return f"<{format_timestamp(time)[1:-1]}>"
