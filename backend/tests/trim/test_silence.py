"""What of the silence is cut off, and how it is measured."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.trim.sounds import make

from app.audio.gapless import GaplessAnalyzer
from app.config import Settings
from app.trim.silence import Span, span_without_silence
from app.trim.waveform import read_waveform


@pytest.mark.parametrize(
    ("leading", "trailing", "span"),
    [
        (0, 12_000, Span(0, 189_000)),
        (6000, 0, Span(5500, 200_000)),
        (6000, 12_000, Span(5500, 189_000)),
        (5000, 5000, None),
        # nothing but silence
        (200_000, 200_000, None),
    ],
)
def test_some_silence_stays(leading: int, trailing: int, span: Span | None) -> None:
    assert span_without_silence(200_000, leading, trailing, 5000) == span


def test_it_can_be_switched_off() -> None:
    assert span_without_silence(200_000, 60_000, 0, 0) is None


@pytest.mark.parametrize("suffix", [".flac", ".mp3"])
async def test_silence_longer_than_the_window(tmp_path: Path, suffix: str) -> None:
    song = make(tmp_path / f"song{suffix}", before=7, sound=6, after=9.6)
    analyzer = GaplessAnalyzer(Settings())
    # a length in whole seconds, as it was rounded up somewhere
    for length in (22.6, 23.0):
        edges = await analyzer.measure_whole(str(song), length)
        assert edges.leading_ms == pytest.approx(7000, abs=150)
        assert edges.trailing_ms == pytest.approx(9600, abs=150)
    edges = await analyzer.measure_edge_silence(str(song), 22.6)
    assert edges.trailing_ms == pytest.approx(9600, abs=150)


async def test_silence_in_the_middle_is_none_of_the_ends(tmp_path: Path) -> None:
    song = make(tmp_path / "song.flac", sound=6, after=0.1)
    edges = await GaplessAnalyzer(Settings()).measure_whole(str(song), 6.1)
    assert edges == type(edges)(0, 0)


async def test_the_waveform(tmp_path: Path) -> None:
    song = make(tmp_path / "song.flac", before=5, sound=5)
    wave = await read_waveform(song, 60)
    assert wave.duration_ms == pytest.approx(10_000, abs=5)
    assert len(wave.peaks) == 600
    assert max(wave.peaks[:295]) == 0
    assert min(wave.peaks[305:595]) >= 35
