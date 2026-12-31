"""Moving the times of a lyrics file."""

from __future__ import annotations

import pytest

from app.lyrics.lrc_shift import shift_lrc

SONG = (
    "\ufeff[ar:Band]\r\n"
    "[length:03:20]\r\n"
    "[00:01.00]Before\r\n"
    "[00:09.50] Just before\r\n"
    "[00:12.34][01:02.34]Twice\r\n"
    "\r\n"
    "[00:20.10] <00:20.10>By <00:20.90>word\r\n"
    "[03:00.00]After the end"
)


def test_only_times_change() -> None:
    assert shift_lrc(SONG, 10_000, 120_000) == (
        "\ufeff[ar:Band]\r\n"
        "[00:00.00] Just before\r\n"
        "[00:02.34][00:52.34]Twice\r\n"
        "\r\n"
        "[00:10.10] <00:10.10>By <00:10.90>word\r\n"
    )


def test_moving_back_and_nothing_to_move() -> None:
    there = shift_lrc("[00:12.34]A\n[01:00.00]B\n", 10_000)
    assert shift_lrc(there, -10_000) == "[00:12.34]A\n[01:00.00]B\n"
    assert shift_lrc("Only words\n", 10_000, 5000) == "Only words\n"


@pytest.mark.parametrize("mark", ["[00:59.999]", "[0:59.9]", "[00:59:99]"])
def test_other_ways_to_write_a_time(mark: str) -> None:
    assert shift_lrc(f"{mark}A", 1000).startswith("[00:5")
