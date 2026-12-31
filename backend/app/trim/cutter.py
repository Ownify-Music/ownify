"""Cut a range out of an audio file without changing what is kept.

Lossy formats keep their packets as they are, so a cut falls on a packet,
20 to 30 ms at most from the chosen place. A lossless file is decoded and
encoded again: the frames of FLAC, copied, would keep the length and the
checksum of the whole file. That its samples are the same is not assumed but
compared. The caller gets a finished copy beside the file and decides when
it takes the file's place.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import mutagen

from app.audio.ffmpeg_runner import run_ffmpeg
from app.core.errors import AudioAnalysisError
from app.pipeline.audio_format import AudioFormat, read_audio_format
from app.pipeline.file_tags_writer import (
    hidden_copy_of,
    sync_to_disk,
    take_mode_and_owner,
)
from app.trim.timed_tags import copy_tags

logger = logging.getLogger(__name__)

#: Files that can be cut, by their suffix.
SUFFIXES = frozenset({".flac", ".mp3", ".m4a", ".mp4", ".opus", ".ogg"})
# codec of :class:`AudioFormat` → the encoder that loses nothing
_LOSSLESS_ENCODERS = {"flac": "flac", "alac": "alac"}
_LOSSLESS_SUFFIXES = {"flac": {".flac"}, "alac": {".m4a", ".mp4"}}
# how far the length may be off before the cut counts as failed
_TOLERANCE_MS = 300
# enough to count the samples by, little enough to keep in memory
MEASURE_RATE = 8000
#: A file of a few bytes may claim to be silent for years.
LONGEST_SECONDS = 12 * 3600


class TrimError(Exception):
    """The file cannot be cut; it is as it was."""


@dataclass(frozen=True)
class CutFile:
    """The finished copy: its place, length and format."""

    path: Path
    duration_ms: int
    format: AudioFormat


def can_cut(path: str | Path | None) -> bool:
    """Whether files of this type can be cut."""
    return path is not None and Path(path).suffix.lower() in SUFFIXES


async def decode_mono(path: str | Path, target: Path, timeout: float) -> int:
    """Decode a file to 16-bit mono at :data:`MEASURE_RATE`; its length in ms.

    Raises:
        AudioAnalysisError: ffmpeg cannot read it, or it is far too long.
    """
    await run_ffmpeg(
        [
            *_ffmpeg(path),
            "-t", str(LONGEST_SECONDS + 1),
            "-ac", "1", "-ar", str(MEASURE_RATE), "-f", "s16le", str(target),
        ],
        timeout=timeout,
        label=Path(path).name,
        tool="decoding",
    )  # fmt: skip
    size = await asyncio.to_thread(lambda: target.stat().st_size)
    length = round(size / 2 * 1000 / MEASURE_RATE)
    if length > LONGEST_SECONDS * 1000:
        raise AudioAnalysisError(f"{Path(path).name} is longer than half a day")
    return length


async def cut_file(source: Path, start_ms: int, end_ms: int, timeout: float) -> CutFile:
    """Write ``[start_ms, end_ms)`` of ``source`` into a hidden copy beside it.

    ``source`` stays as it is; the caller moves or removes the copy.

    Raises:
        TrimError: the range could not be cut out unharmed.
    """
    copy = hidden_copy_of(source)
    try:
        with tempfile.TemporaryDirectory(prefix="ownify-trim-") as folder:
            return await _cut(source, copy, start_ms, end_ms, timeout, Path(folder))
    except (AudioAnalysisError, mutagen.MutagenError, OSError, ValueError) as error:
        await asyncio.to_thread(discard, copy)
        raise TrimError(f"{source.name} not trimmed: {error}") from error
    except BaseException:
        await asyncio.to_thread(discard, copy)
        raise


def discard(copy: Path) -> None:
    """Remove a copy nobody needs (blocking)."""
    with suppress(OSError):
        copy.unlink(missing_ok=True)


async def _cut(
    source: Path, copy: Path, start_ms: int, end_ms: int, timeout: float, work: Path
) -> CutFile:
    old = await asyncio.to_thread(read_audio_format, str(source))
    if old is None or not can_cut(source):
        raise ValueError("a type of file that cannot be cut")
    if old.lossless:
        await _cut_exactly(source, copy, old, (start_ms, end_ms), timeout, work)
    else:
        await _run(
            source,
            [
                "-ss", _seconds(start_ms), "-to", _seconds(end_ms),
                *_audio_only("copy"), str(copy),
            ],
            timeout,
        )  # fmt: skip
    length = await decode_mono(copy, work / "copy.pcm", timeout)
    if abs(length - (end_ms - start_ms)) > _TOLERANCE_MS:
        raise ValueError(f"{length} ms came out instead of {end_ms - start_ms}")
    new = await asyncio.to_thread(_finish, source, copy, start_ms, length)
    return CutFile(copy, length, new)


async def _cut_exactly(
    source: Path,
    copy: Path,
    known: AudioFormat,
    span: tuple[int, int],
    timeout: float,
    work: Path,
) -> None:
    encoder = _LOSSLESS_ENCODERS.get(known.codec)
    if (
        encoder is None
        or not known.sample_rate
        or source.suffix.lower() not in _LOSSLESS_SUFFIXES[encoder]
    ):
        raise ValueError(f"{known.codec} in {source.suffix} cannot be cut")
    first, last = (round(at * known.sample_rate / 1000) for at in span)
    chosen = f"atrim=start_sample={first}:end_sample={last},asetpts=N/SR/TB"
    await _run(source, ["-af", chosen, *_audio_only(encoder), str(copy)], timeout)
    before = await _checksum(source, ["-af", chosen], work / "before", timeout)
    after = await _checksum(copy, [], work / "after", timeout)
    if before != after:
        raise ValueError("the samples are not the same")


async def _checksum(
    path: Path, options: Sequence[str], target: Path, timeout: float
) -> str:
    """The MD5 of the decoded samples."""
    await _run(
        path,
        [*options, "-map", "0:a:0", "-c:a", "pcm_s32le", "-f", "md5", str(target)],
        timeout,
    )
    return await asyncio.to_thread(target.read_text)


def _finish(source: Path, copy: Path, start_ms: int, length_ms: int) -> AudioFormat:
    copy_tags(source, copy, start_ms, length_ms)
    found = read_audio_format(str(copy))
    if found is None:
        raise ValueError("the trimmed file cannot be read")
    take_mode_and_owner(source, copy)
    sync_to_disk(copy)
    return found


async def _run(source: Path, options: Sequence[str], timeout: float) -> None:
    await run_ffmpeg(
        [*_ffmpeg(source), *options], timeout=timeout, label=source.name, tool="trim"
    )


def _ffmpeg(path: str | Path) -> list[str]:
    return ["ffmpeg", "-nostdin", "-nostats", "-hide_banner", "-y", "-i", str(path)]


def _audio_only(codec: str) -> list[str]:
    # the tags and the picture are written afterwards, all of them
    return [
        "-map",
        "0:a:0",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-c:a",
        codec,
    ]


def _seconds(milliseconds: int) -> str:
    return f"{milliseconds / 1000:.3f}"
