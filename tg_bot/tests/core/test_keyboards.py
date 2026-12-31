"""Rows of buttons whose labels do not fit next to each other."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton

from app.core.keyboards import rows_that_fit


def _rows(*labels: list[str]) -> list[list[str]]:
    rows = [
        [InlineKeyboardButton(text=text, callback_data="x") for text in row]
        for row in labels
    ]
    return [[button.text for button in row] for row in rows_that_fit(rows)]


def test_a_row_that_fits_stays() -> None:
    assert _rows(["a" * 10] * 4) == [["a" * 10] * 4]


def test_two_buttons_are_never_split() -> None:
    assert _rows(["a" * 30, "b" * 30]) == [["a" * 30, "b" * 30]]


def test_a_long_row_continues_below() -> None:
    assert _rows(["a" * 25, "b" * 10, "c" * 10], ["d"]) == [
        ["a" * 25, "b" * 10],
        ["c" * 10],
        ["d"],
    ]


def test_a_label_longer_than_the_row() -> None:
    assert _rows(["a" * 50, "b", "c"]) == [["a" * 50], ["b", "c"]]
