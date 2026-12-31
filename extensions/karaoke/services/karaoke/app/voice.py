"""Taking the voice out of a song, with a constant amount of memory."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any

import numpy as np

from app import sound

# what the model hears at once, about 7.8 s
CHUNK = 343_980
# how much two chunks have in common; there one fades into the other
OVERLAP = CHUNK // 10
STEP = CHUNK - OVERLAP
_VOCALS = 3

# called with the seconds that are done; may raise to stop
Told = Callable[[float], None]


def without_voice(
    source: Path, target: Path, model: Any, *, deep: bool, told: Told
) -> None:
    """Write ``source`` without its voice as a FLAC file."""
    with sound.flac_writer(target, deep=deep) as out:
        done = 0
        for mix, voice in _split(source, model):
            out.write(sound.bytes_of(mix - voice))
            done += mix.shape[1]
            told(done / sound.RATE)


def only_voice(source: Path, scratch: Path, model: Any, told: Told) -> np.ndarray:
    """The voice of ``source`` as speech models hear it: one channel, 16 kHz."""
    with scratch.open("wb") as out:
        done = 0
        for mix, voice in _split(source, model):
            out.write(voice.mean(axis=0).astype(np.float32).tobytes())
            done += mix.shape[1]
            told(done / sound.RATE)
    return sound.speech_of(scratch)


def _split(source: Path, model: Any) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The mix and its voice, piece after piece, without a gap."""
    return split(sound.pieces(source, STEP), model)


def split(
    steps: Iterable[np.ndarray], model: Any
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """The mix and its voice for pieces of :data:`STEP` samples."""
    rising = np.linspace(0, 1, OVERLAP, dtype=np.float32)
    tail: np.ndarray | None = None
    for mix, following in _with_next(steps):
        chunk = np.concatenate([mix, following[:, :OVERLAP]], axis=1)
        voice = _voice_of(chunk, model)
        if tail is not None:
            shared = min(OVERLAP, voice.shape[1], tail.shape[1])
            fade = rising[:shared]
            voice[:, :shared] = voice[:, :shared] * fade + tail[:, :shared] * (1 - fade)
        length = mix.shape[1]
        tail = voice[:, length:]
        yield mix, voice[:, :length]


def _with_next(
    steps: Iterable[np.ndarray],
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    before: np.ndarray | None = None
    for step in steps:
        if before is not None:
            yield before, step
        before = step
    if before is not None:
        yield before, before[:, :0]


def _voice_of(chunk: np.ndarray, model: Any) -> np.ndarray:
    length = chunk.shape[1]
    padded = np.pad(chunk, ((0, 0), (0, CHUNK - length)))[None].astype(np.float32)
    return model.run(None, {"mix": padded})[0][0, _VOCALS, :, :length].copy()
