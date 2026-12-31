"""Audio formats read from generated files, quality labels and ranking."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from app.config import Settings
from app.pipeline.audio_format import (
    AudioFormat,
    any_lossy,
    audio_quality,
    lowest_format,
    read_audio_format,
)
from app.pipeline.file_importer import FileImporter


def _generate(target: Path, *codec_args: str) -> Path:
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1:sample_rate=96000",
            *codec_args,
            str(target),
        ],
        check=True,
    )
    return target


@pytest.mark.parametrize(
    ("name", "args", "expected"),
    [
        (
            "a.flac",
            ["-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24"],
            ("flac", True, 24, 96000),
        ),
        (
            "b.flac",
            ["-c:a", "flac", "-ar", "44100", "-sample_fmt", "s16"],
            ("flac", True, 16, 44100),
        ),
        (
            "c.m4a",
            ["-c:a", "alac", "-ar", "48000", "-sample_fmt", "s16p"],
            ("alac", True, 16, 48000),
        ),
        (
            "d.m4a",
            ["-c:a", "aac", "-ar", "44100", "-b:a", "256k"],
            ("aac", False, None, 44100),
        ),
        (
            "e.mp3",
            ["-c:a", "libmp3lame", "-ar", "44100", "-b:a", "320k"],
            ("mp3", False, None, 44100),
        ),
        (
            "f.opus",
            ["-c:a", "libopus", "-ar", "48000", "-b:a", "160k"],
            ("opus", False, None, 48000),
        ),
    ],
)
def test_read_audio_format(
    tmp_path: Path, name: str, args: list[str], expected: tuple
) -> None:
    fmt = read_audio_format(str(_generate(tmp_path / name, *args)))

    assert fmt is not None
    assert (fmt.codec, fmt.lossless, fmt.bit_depth, fmt.sample_rate) == expected
    if not fmt.lossless:
        assert fmt.bitrate_kbps


def test_unreadable_files_have_no_format(tmp_path: Path) -> None:
    garbage = tmp_path / "x.flac"
    garbage.write_bytes(b"not audio at all")

    assert read_audio_format(str(garbage)) is None
    assert read_audio_format(str(tmp_path / "missing.flac")) is None


@pytest.mark.parametrize(
    ("fmt", "label"),
    [
        (AudioFormat("flac", True, 24, 96000), "FLAC 24/96"),
        (AudioFormat("flac", True, 16, 44100), "FLAC 16/44.1"),
        (AudioFormat("alac", True, 24, 48000), "ALAC 24/48"),
        (AudioFormat("aac", False, None, 44100, 256), "AAC 256"),
        (AudioFormat("opus", False, None, 48000, 160), "Opus 160"),
        (AudioFormat("mp3", False, None, 44100, 320), "MP3 320"),
        (AudioFormat("flac", True), "FLAC"),
        (AudioFormat("weird", False), "WEIRD"),
    ],
)
def test_labels(fmt: AudioFormat, label: str) -> None:
    assert fmt.label() == label


def test_the_lowest_format_decides() -> None:
    hires = AudioFormat("flac", True, 24, 96000)
    cd = AudioFormat("flac", True, 16, 44100)
    mp3 = AudioFormat("mp3", False, None, 44100, 320)

    assert lowest_format([hires, cd, None]) == cd
    assert audio_quality([hires, mp3, cd]) == "MP3 320"
    assert audio_quality([None]) is None
    assert any_lossy([hires, mp3]) is True
    assert any_lossy([hires, None]) is False


async def test_the_importer_records_each_file_format(tmp_path: Path) -> None:
    source = _generate(
        tmp_path / "src.flac", "-c:a", "flac", "-ar", "44100", "-sample_fmt", "s16"
    )
    importer = FileImporter(Settings(music_dir=str(tmp_path / "music")))

    tracks = await importer.import_files([str(source)], "A", "B", "r")
    single = await importer.import_single_track(str(source), "A", "C", "T", 1)

    assert tracks[0].format == AudioFormat(
        "flac", True, 16, 44100, tracks[0].format.bitrate_kbps
    )
    assert single.format is not None and single.format.label() == "FLAC 16/44.1"
