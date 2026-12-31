"""When every word is sung.

The text is known, so nothing is recognized: the word model says for every
fiftieth of a second how likely each letter is, and the best path through
that which spells the text gives the times (forced alignment, CTC).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, NamedTuple

import numpy as np

from app.lines import BLANK, SPACE, Line, letters_of
from app.sound import SPEECH_RATE

# samples per output of the model, and outputs per second
_HOP = 320
FPS = SPEECH_RATE // _HOP
_FRAME_MS = 1000 // FPS
# the model hears this many seconds at once, and as many around them
_CHUNK = 20
_CONTEXT = 4
# words of a line with a time stay about there, or it costs them this much
_SLACK = FPS
_PENALTY = 5.0
# How much better the text fits than the same text with the letters of its
# lines turned round, per letter: more than 1.2 for the lyrics that are sung,
# at most 0.3 for others, whatever the voice sounds like
_LEAST_GAIN = 0.6
# a text that fits this well is right even if turning it round changes little
_FITS = -4.0
# pieces the model has no letters for, at most
_MOST_UNKNOWN = 0.5
# a last word is held a little longer than its letters sound
_HELD_MS = 400
_NEVER = -1e9

Told = Callable[[float], None]


class MismatchError(Exception):
    """This text is not what is sung."""


class Spelled(NamedTuple):
    """The text as a path: letters with optional spaces between the pieces."""

    # columns of the scores
    letters: np.ndarray
    # the piece of each letter, -1 for a space
    owner: np.ndarray
    # first and last output each letter should be at
    window: tuple[np.ndarray, np.ndarray]


def time_words(
    speech: np.ndarray,
    lines: Sequence[Line],
    tokens: Mapping[str, int],
    model: Any,
    told: Told = lambda _seconds: None,
) -> list[dict[str, Any]]:
    """The lines with the times of their pieces, as the backend takes them.

    Raises:
        MismatchError: the text does not fit the voice.
    """
    pieces = [piece for line in lines for piece in line.pieces]
    letters = [letters_of(piece, tokens) for piece in pieces]
    unknown = sum(not found for found in letters)
    if unknown > len(pieces) * _MOST_UNKNOWN:
        raise MismatchError("the model does not know these letters")
    columns = [BLANK, SPACE, *sorted({n for word in letters for n in word})]
    scores = listen(speech, columns, model, told)
    path = _spell(lines, letters, columns)
    if len(path.letters) > len(scores):
        raise MismatchError("more text than anybody sings in that time")
    frames, fit = align(scores, path, len(pieces))
    count = sum(map(len, letters))
    if fit / count < _FITS:
        turned = _spell(lines, _turned_round(lines, letters), columns)
        gain = (fit - _walk(scores, turned, None).max()) / count
        if gain < _LEAST_GAIN:
            raise MismatchError(f"fits no better than nonsense: {gain:.2f}")
    return _timed(lines, _filled(frames, len(scores)))


def listen(
    speech: np.ndarray, columns: Sequence[int], model: Any, told: Told
) -> np.ndarray:
    """How likely each of the letters is at every fiftieth of a second."""
    total = -(-len(speech) // _HOP)
    scores = np.full((total, len(columns)), np.log(1e-6), np.float32)
    scores[:, 0] = 0.0
    step = _CHUNK * SPEECH_RATE
    around = _CONTEXT * SPEECH_RATE
    for start in range(0, len(speech), step):
        first = max(0, start - around)
        heard = speech[first : start + step + around]
        heard = (heard - heard.mean()) / np.sqrt(heard.var() + 1e-5)
        found = model.run(None, {"x": heard[None].astype(np.float32)})[0][0]
        found = found - np.logaddexp.reduce(found, axis=1, keepdims=True)
        skipped, at = (start - first) // _HOP, start // _HOP
        kept = found[skipped : skipped + _CHUNK * FPS][: total - at]
        scores[at : at + len(kept)] = kept[:, columns]
        told(min(len(speech), start + step) / SPEECH_RATE)
    return scores


def _spell(
    lines: Sequence[Line], letters: Sequence[Sequence[int]], columns: Sequence[int]
) -> Spelled:
    column = {number: index for index, number in enumerate(columns)}
    path: list[tuple[int, int, float, float]] = []
    piece = 0
    for index, line in enumerate(lines):
        low, high = _window(lines, index)
        for _ in line.pieces:
            if letters[piece]:
                if path:
                    path.append((column[SPACE], -1, -np.inf, np.inf))
                path += [(column[n], piece, low, high) for n in letters[piece]]
            piece += 1
    found = np.array(path, dtype=float).reshape(-1, 4)
    return Spelled(
        found[:, 0].astype(int), found[:, 1].astype(int), (found[:, 2], found[:, 3])
    )


def _window(lines: Sequence[Line], index: int) -> tuple[float, float]:
    begin = lines[index].time_ms
    if begin is None:
        return -np.inf, np.inf
    later = (line.time_ms for line in lines[index + 1 :] if line.time_ms is not None)
    end = next((time for time in later if time > begin), None)
    return (
        begin / _FRAME_MS - _SLACK,
        np.inf if end is None else end / _FRAME_MS + _SLACK,
    )


def _turned_round(
    lines: Sequence[Line], letters: Sequence[Sequence[int]]
) -> list[list[int]]:
    """The letters of every line from its end, in words as long as before."""
    turned, at = [], 0
    for line in lines:
        own = letters[at : at + len(line.pieces)]
        at += len(line.pieces)
        left = iter([letter for word in own for letter in word][::-1])
        turned += [[next(left) for _ in word] for word in own]
    return turned


def align(
    scores: np.ndarray, path: Spelled, pieces: int
) -> tuple[list[tuple[int, int] | None], float]:
    """First output and the one after the last of every piece; how well it fits."""
    came = np.zeros((len(scores), 2 * len(path.letters) + 1), np.int8)
    best = _walk(scores, path, came)
    state = len(best) - 1 if best[-1] >= best[-2] else len(best) - 2
    fit = float(best[state])
    owned: list[list[int]] = [[] for _ in range(pieces)]
    for at in range(len(scores) - 1, -1, -1):
        if state % 2 and path.owner[state // 2] >= 0:
            owned[path.owner[state // 2]].append(at)
        state -= int(came[at, state])
    return [(at[-1], at[0] + 1) if at else None for at in owned], fit


def _walk(scores: np.ndarray, path: Spelled, came: np.ndarray | None) -> np.ndarray:
    """The best sums at the end of the text; ``came`` gets the steps taken.

    The path is ``blank letter blank letter … blank``; a blank between two
    different letters may be left out, and a space may be a blank.
    """
    states = 2 * len(path.letters) + 1
    label = np.zeros(states, int)
    label[1::2] = path.letters
    is_space = np.zeros(states, bool)
    is_space[1::2] = path.owner < 0
    low, high = np.full(states, -np.inf), np.full(states, np.inf)
    low[1::2], high[1::2] = path.window
    may_skip = np.zeros(states, bool)
    may_skip[3::2] = path.letters[1:] != path.letters[:-1]

    def heard(at: int) -> np.ndarray:
        here = scores[at, label]
        here = np.where(is_space, np.maximum(here, scores[at, 0]), here)
        return here - _PENALTY * ((at < low) | (at > high))

    best = np.full(states, _NEVER)
    best[:2] = heard(0)[:2]
    for at in range(1, len(scores)):
        one, two = np.full(states, _NEVER), np.full(states, _NEVER)
        one[1:] = best[:-1]
        two[2:] = np.where(may_skip[2:], best[:-2], _NEVER)
        choices = np.stack([best, one, two])
        if came is not None:
            came[at] = choices.argmax(axis=0)
        best = choices.max(axis=0) + heard(at)
    return best[-2:] if came is None else best


def _filled(
    frames: Sequence[tuple[int, int] | None], total: int
) -> list[tuple[int, int]]:
    """Pieces without a letter the model knows stand between their neighbours."""
    found: list[tuple[int, int]] = []
    for index, frame in enumerate(frames):
        if frame is None:
            begin = found[-1][1] if found else 0
            later = (other[0] for other in frames[index + 1 :] if other)
            end = next(later, min(total, begin + FPS // 2))
            frame = (begin, max(begin, end))
        found.append(frame)
    return found


def _timed(
    lines: Sequence[Line], frames: Sequence[tuple[int, int]]
) -> list[dict[str, Any]]:
    timed, at = [], 0
    for line in lines:
        own = frames[at : at + len(line.pieces)]
        at += len(line.pieces)
        following = frames[at][0] * _FRAME_MS if at < len(frames) else None
        end = own[-1][1] * _FRAME_MS + _HELD_MS
        if following is not None:
            end = max(own[-1][1] * _FRAME_MS, min(end, following))
        words = [
            {"start_ms": a * _FRAME_MS, "end_ms": b * _FRAME_MS, "text": piece}
            for piece, (a, b) in zip(line.pieces, own, strict=True)
        ]
        words[-1]["end_ms"] = end
        begin = words[0]["start_ms"] if line.time_ms is None else line.time_ms
        timed.append({"time_ms": begin, "words": words})
    return timed
