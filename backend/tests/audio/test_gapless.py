"""Tests for gapless analysis: LAME tag parsing, FLAC sample validation,
edge-silence measurement, and continuous-album classification."""

from __future__ import annotations

import asyncio
import struct
from pathlib import Path

import pytest

from app.audio.gapless import (
    EdgeSilence,
    FlacStreamCheck,
    GaplessAnalyzer,
    LameGaplessInfo,
    _leading_ms,
    _parse_silences,
    _trailing_ms,
    classify_continuous_album,
    parse_lame_tag,
    validate_flac_samples,
)
from app.config import Settings
from app.core.errors import AudioAnalysisError


def _build_frame(
    marker: bytes = b"Info",
    encoder: bytes = b"LAME3.100",
    delay_triple: bytes = b"\x24\x06\x8a",
    tail: bytes = b"",
) -> bytes:
    """A minimal MP3 first frame: header + Xing/Info header (flags + two
    counters) + encoder string + the delay/padding triple + padding."""
    xing_header = marker + struct.pack(">I", 0x0007) + struct.pack(">I", 100) * 2
    gap = b"\x00" * max(0, 21 - len(encoder))
    body = xing_header + encoder + gap + delay_triple + tail
    # MPEG1 Layer III, 128 kbps, 44100 Hz, no padding: frame = 413 bytes.
    frame_header = bytes([0xFF, 0xFB, 0x90, 0x00])
    padding = b"\x00" * (413 - len(frame_header) - len(body))
    return frame_header + body + padding


def _build_id3v2(padding_size: int = 64) -> bytes:
    """A minimal 10-byte ID3v2.3 header + padding (syncsafe size)."""
    size_bytes = bytes(
        [
            (padding_size >> 21) & 0x7F,
            (padding_size >> 14) & 0x7F,
            (padding_size >> 7) & 0x7F,
            padding_size & 0x7F,
        ]
    )
    return b"ID3" + bytes([0x03, 0x00, 0x00]) + size_bytes + b"\x00" * padding_size


def _write(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


class TestParseLameTag:
    def test_documented_example_values(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "track.mp3", _build_frame())
        info = parse_lame_tag(str(path))
        assert isinstance(info, LameGaplessInfo)
        assert info.enc_delay == 0x240 == 576
        assert info.enc_padding == 0x68A == 1674
        assert info.encoder == "LAME3.100"
        assert info.gapless_capable is True

    def test_id3v2_prefix_skipped_same_result(self, tmp_path: Path) -> None:
        bare = parse_lame_tag(str(_write(tmp_path, "bare.mp3", _build_frame())))
        prefixed = parse_lame_tag(
            str(_write(tmp_path, "tagged.mp3", _build_id3v2() + _build_frame()))
        )
        assert bare == prefixed

    def test_lavf_encoder_variant(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "lavf.mp3", _build_frame(encoder=b"Lavf58.76.100"))
        info = parse_lame_tag(str(path))
        assert info is not None
        assert info.encoder.startswith("Lavf")
        assert info.enc_delay == 576
        assert info.enc_padding == 1674

    def test_zero_delay_padding_not_gapless_capable(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "zero.mp3", _build_frame(delay_triple=b"\x00\x00\x00"))
        info = parse_lame_tag(str(path))
        assert info is not None
        assert info.enc_delay == 0
        assert info.enc_padding == 0
        assert info.gapless_capable is False

    def test_no_xing_info_marker_returns_none(self, tmp_path: Path) -> None:
        path = _write(tmp_path, "plain.mp3", b"\x00" * 512)
        assert parse_lame_tag(str(path)) is None

    def test_marker_without_encoder_string_returns_none(self, tmp_path: Path) -> None:
        path = _write(
            tmp_path, "noenc.mp3", _build_frame(encoder=b"", tail=b"\x00" * 64)
        )
        assert parse_lame_tag(str(path)) is None

    def test_truncated_delay_triple_returns_none(self, tmp_path: Path) -> None:
        # The delay/padding triple sits at byte 29; keep only 30 bytes so
        # the triple is cut short inside the read window.
        path = _write(tmp_path, "trunc.mp3", _build_frame()[:30])
        assert parse_lame_tag(str(path)) is None

    def test_missing_file_returns_none(self, tmp_path: Path) -> None:
        assert parse_lame_tag(str(tmp_path / "absent.mp3")) is None

    def test_garbage_bytes_never_raise(self, tmp_path: Path) -> None:
        garbage = [b"", b"ID3", b"ID3\xff\xff\xff\xff", b"\xff" * 100, b"Xing"]
        for i, data in enumerate(garbage):
            path = _write(tmp_path, f"garbage{i}.mp3", data)
            assert parse_lame_tag(str(path)) is None


class TestValidateFlacSamples:
    def test_real_sine_flac_consistent(self, sine_flac: Path) -> None:
        check = validate_flac_samples(str(sine_flac))
        assert isinstance(check, FlacStreamCheck)
        assert check.sample_count_consistent is True
        assert check.sample_rate == 44100
        assert check.total_samples == 88200
        assert check.length_seconds == 2.0

    def test_corrupted_streaminfo_inconsistent(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """A declared sample count that no longer matches the stream."""

        class _FakeInfo:
            total_samples = 100
            sample_rate = 44100
            length = 2.0

        class _FakeFLAC:
            def __init__(self, _path: str) -> None:
                self.info = _FakeInfo()

        monkeypatch.setattr("app.audio.gapless.FLAC", _FakeFLAC)
        path = _write(tmp_path, "fake.flac", b"fLaC" + b"\x00" * 64)
        check = validate_flac_samples(str(path))
        assert check is not None
        assert check.total_samples == 100
        assert check.sample_count_consistent is False

    def test_not_a_flac_returns_none(self, tmp_path: Path) -> None:
        path = tmp_path / "fake.flac"
        path.write_bytes(b"not a flac file at all")
        assert validate_flac_samples(str(path)) is None

    def test_missing_file_returns_none(self, tmp_path: Path) -> None:
        assert validate_flac_samples(str(tmp_path / "absent.flac")) is None


class _FakeProc:
    """Mimics asyncio's Process: ``returncode`` stays ``None`` while running."""

    def __init__(self, stderr: bytes, returncode: int, delay: float = 0.0):
        self._stderr = stderr
        self._delay = delay
        self._exit_code = returncode
        self.returncode: int | None = None
        self.killed = False

    async def communicate(self) -> tuple[bytes, bytes]:
        if self._delay:
            await asyncio.sleep(self._delay)
        self.returncode = self._exit_code
        return b"", self._stderr

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9

    async def wait(self) -> int:
        return self.returncode if self.returncode is not None else 0


def _patch_exec(monkeypatch: pytest.MonkeyPatch, *procs: _FakeProc) -> list[list[str]]:
    calls: list[list[str]] = []

    async def _fake_exec(*args: str, **kwargs: object) -> _FakeProc:
        calls.append(list(args))
        return procs[min(len(calls) - 1, len(procs) - 1)]

    monkeypatch.setattr(
        "app.audio.ffmpeg_runner.asyncio.create_subprocess_exec", _fake_exec
    )
    return calls


def _gapless_settings() -> Settings:
    return Settings(
        gapless_noise_floor_db=-50,
        gapless_min_silence_s=0.3,
        gapless_edge_seconds=5.0,
        gapless_continuous_ratio=0.8,
    )


_CANNED_HEAD = (
    "[silencedetect @ 0x7f8a] silence_start: 0\n"
    "[silencedetect @ 0x7f8a] silence_end: 1.023 | silence_duration: 1.023\n"
)
_CANNED_TAIL = "[silencedetect @ 0x7f8a] silence_start: 2.5\n"


class TestMeasureEdgeSilence:
    @pytest.mark.asyncio
    async def test_padded_flac_reports_both_edges(self, padded_flac: Path) -> None:
        analyzer = GaplessAnalyzer(_gapless_settings())
        edges = await analyzer.measure_edge_silence(str(padded_flac), 4.0)
        assert edges.leading_ms == pytest.approx(1000, abs=200)
        assert edges.trailing_ms == pytest.approx(1000, abs=200)

    @pytest.mark.asyncio
    async def test_pure_sine_reports_zero_edges(self, sine_flac: Path) -> None:
        analyzer = GaplessAnalyzer(_gapless_settings())
        edges = await analyzer.measure_edge_silence(str(sine_flac), 2.0)
        assert edges.leading_ms == 0
        assert edges.trailing_ms == 0

    @pytest.mark.asyncio
    async def test_canned_stderr_parsed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        head = _FakeProc(_CANNED_HEAD.encode(), returncode=0)
        tail = _FakeProc(_CANNED_TAIL.encode(), returncode=0)
        _patch_exec(monkeypatch, head, tail)
        analyzer = GaplessAnalyzer(_gapless_settings())
        edges = await analyzer.measure_edge_silence("/m/a/01.flac", 6.0)
        assert edges.leading_ms == 1023
        assert edges.trailing_ms == 2500

    @pytest.mark.asyncio
    async def test_empty_stderr_zero_edges(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        proc = _FakeProc(b"", returncode=0)
        calls = _patch_exec(monkeypatch, proc)
        analyzer = GaplessAnalyzer(_gapless_settings())
        edges = await analyzer.measure_edge_silence("/m/a/01.flac", 6.0)
        assert edges == EdgeSilence(leading_ms=0, trailing_ms=0)
        assert len(calls) == 2

    @pytest.mark.asyncio
    async def test_argv_head_and_tail(self, monkeypatch: pytest.MonkeyPatch) -> None:
        proc = _FakeProc(b"", returncode=0)
        calls = _patch_exec(monkeypatch, proc)
        analyzer = GaplessAnalyzer(_gapless_settings())
        await analyzer.measure_edge_silence("/m/a/01.flac", 6.0)

        head, tail = calls
        assert head[:5] == ["ffmpeg", "-nostats", "-hide_banner", "-t", "5.0"]
        assert head[5:7] == ["-i", "/m/a/01.flac"]
        assert "silencedetect=noise=-50dB:d=0.3" in head
        assert head[-3:] == ["-f", "null", "-"]

        assert tail[:5] == ["ffmpeg", "-nostats", "-hide_banner", "-ss", "1.0"]
        assert tail[5:7] == ["-i", "/m/a/01.flac"]
        assert "silencedetect=noise=-50dB:d=0.3" in tail
        assert tail[-3:] == ["-f", "null", "-"]

    @pytest.mark.asyncio
    async def test_nonzero_exit_code_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        proc = _FakeProc(b"boom", returncode=1)
        _patch_exec(monkeypatch, proc)
        analyzer = GaplessAnalyzer(_gapless_settings())
        with pytest.raises(AudioAnalysisError, match="exited with code 1"):
            await analyzer.measure_edge_silence("/m/broken.flac", 4.0)

    @pytest.mark.asyncio
    async def test_timeout_kills_process_and_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        proc = _FakeProc(b"", returncode=0, delay=5.0)
        _patch_exec(monkeypatch, proc)
        analyzer = GaplessAnalyzer(Settings(ebur128_timeout_seconds=0))
        with pytest.raises(AudioAnalysisError, match="timeout after 0s"):
            await analyzer.measure_edge_silence("/m/slow.flac", 4.0)
        assert proc.killed


class TestSilenceParsing:
    def test_parse_pairs_in_order(self) -> None:
        text = (
            "silence_start: 0\n"
            "silence_end: 1.0 | silence_duration: 1.0\n"
            "silence_start: 3.5\n"
            "silence_end: 4.0 | silence_duration: 0.5\n"
        )
        assert _parse_silences(text) == [(0.0, 1.0), (3.5, 4.0)]

    def test_parse_unclosed_silence(self) -> None:
        assert _parse_silences("silence_start: 2.5\n") == [(2.5, None)]

    def test_leading_ignores_midfile_silence(self) -> None:
        text = "silence_start: 1.0\nsilence_end: 1.5\n"
        assert _leading_ms(text, 5.0) == 0

    def test_leading_unclosed_uses_window(self) -> None:
        assert _leading_ms("silence_start: 0\n", 5.0) == 5000

    def test_trailing_ignores_silence_ending_before_window_end(self) -> None:
        text = "silence_start: 1.0\nsilence_end: 1.5\n"
        assert _trailing_ms(text, 6.0, 5.0) == 0

    def test_trailing_negative_clamped_to_zero(self) -> None:
        assert _trailing_ms("silence_start: 4.9\n", 4.5, 5.0) == 0


def _edge(leading_ms: int, trailing_ms: int) -> EdgeSilence:
    return EdgeSilence(leading_ms=leading_ms, trailing_ms=trailing_ms)


class TestClassifyContinuousAlbum:
    def test_all_seamless(self) -> None:
        edges = [_edge(0, 0), _edge(0, 0), _edge(0, 0)]
        assert classify_continuous_album(edges, 300, 0.8) == 1

    def test_mostly_gapped(self) -> None:
        edges = [_edge(0, 0), _edge(0, 5000), _edge(0, 0), _edge(0, 0)]
        assert classify_continuous_album(edges, 300, 0.8) == 0

    def test_exactly_at_ratio(self) -> None:
        # 5 boundaries, 4 seamless -> 4/5 == 0.8 -> continuous.
        edges = [
            _edge(0, 0),
            _edge(0, 0),
            _edge(0, 0),
            _edge(0, 0),
            _edge(0, 5000),
            _edge(0, 0),
        ]
        assert classify_continuous_album(edges, 300, 0.8) == 1

    def test_both_sides_required_for_seamless(self) -> None:
        # A gapped leading edge breaks the boundary even with a silent tail.
        edges = [_edge(0, 0), _edge(5000, 0), _edge(0, 0)]
        assert classify_continuous_album(edges, 300, 0.8) == 0

    def test_single_track_returns_none(self) -> None:
        assert classify_continuous_album([_edge(0, 0)], 300, 0.8) is None

    def test_empty_returns_none(self) -> None:
        assert classify_continuous_album([], 300, 0.8) is None
