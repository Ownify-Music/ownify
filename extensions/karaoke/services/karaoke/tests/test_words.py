"""Lines, letters and the best path through the model's output."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from tests.conftest import LETTERS, WordModel, number_of

from app import voice
from app.lines import Line, letters_of, lines_of, read_tokens
from app.words import MismatchError, time_words

TOKENS = {letter: number_of(letter) for letter in LETTERS if letter != " "}


def _speech(seconds: float) -> np.ndarray:
    return np.random.default_rng(1).normal(size=int(16_000 * seconds)).astype("f4")


def _times(lines: list[Line], *sung: tuple[str, float], seconds: float = 10) -> list:
    model = WordModel()
    model.sung = list(sung)
    found = time_words(_speech(seconds), lines, TOKENS, model)
    return [
        [(word["text"], word["start_ms"]) for word in line["words"]] for line in found
    ]


def test_what_is_lit_up_at_once() -> None:
    lines = lines_of(
        [
            {"time_ms": 5, "text": " All  night "},
            {"time_ms": 7, "text": "愛よ、baby"},
            {"time_ms": 9, "text": ""},
            {"time_ms": None, "text": "【サビ】"},
        ]
    )
    assert lines == [Line(5, ["All ", "night"]), Line(7, ["愛", "よ、", "baby"])]


def test_letters_the_model_knows(tmp_path: Path) -> None:
    path = tmp_path / "tokens.txt"
    path.write_text("<s> 0\n  4\ne 5\n' 6\né 7\n", encoding="utf-8")
    tokens = read_tokens(path)
    assert (tokens["<s>"], tokens[" "], tokens["é"]) == (0, 4, 7)
    assert letters_of("E\u0301’E! 9 ", tokens) == [7, 6, 5]


def test_a_letter_sung_twice() -> None:
    lines = [Line(None, ["oo ", "o"])]
    assert _times(lines, ("o", 1.0), ("o", 1.5), ("o", 3.0)) == [
        [("oo ", 1000), ("o", 3000)]
    ]


def test_a_repeated_line_stays_near_its_time() -> None:
    lines = [Line(1000, ["go"]), Line(6000, ["go"])]
    sung = [("g", 1.0), ("o", 1.1), ("g", 3.5), ("o", 3.6), ("g", 6.0), ("o", 6.1)]
    assert _times(lines, *sung) == [[("go", 1000)], [("go", 6000)]]


def test_words_without_known_letters_stand_between() -> None:
    lines = [Line(None, ["a ", "99 ", "b ", "7"])]
    assert _times(lines, ("a", 1.0), ("b", 4.0)) == [
        [("a ", 1000), ("99 ", 1020), ("b ", 4000), ("7", 4020)]
    ]


def test_longer_than_the_model_hears_at_once() -> None:
    lines = [Line(None, ["a ", "b ", "c "])]
    found = _times(lines, ("a", 1.0), ("b", 20.0), ("c", 44.0), seconds=50)
    assert found == [[("a ", 1000), ("b ", 20_000), ("c ", 44_000)]]


@pytest.mark.parametrize(
    "pieces", [["nobody ", "sings ", "this"], ["жук"], ["a " * 400], ["ab"] * 400]
)
def test_other_lyrics(pieces: list[str]) -> None:
    with pytest.raises(MismatchError):
        _times([Line(None, pieces)], ("a", 1.0), ("b", 2.0))


@pytest.mark.parametrize("length", [1000, voice.STEP, voice.STEP + 1, 700_000])
def test_pieces_without_a_seam(length: int) -> None:
    mix = np.random.default_rng(2).normal(size=(2, length)).astype(np.float32)
    steps = [mix[:, at : at + voice.STEP] for at in range(0, length, voice.STEP)]

    class Half:
        def run(self, _outputs: None, inputs: dict[str, np.ndarray]) -> list:
            return [np.repeat(inputs["mix"][:, None], 4, axis=1) / 2]

    found = list(voice.split(iter(steps), Half()))
    assert np.array_equal(np.concatenate([m for m, _ in found], axis=1), mix)
    together = np.concatenate([v for _, v in found], axis=1)
    assert np.allclose(together, mix / 2, atol=1e-6)
