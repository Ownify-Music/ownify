"""Unit tests for CJK script detection, romanization, and line assembly."""

from __future__ import annotations

import logging
import sys
import types

import pytest

from app.lyrics import romanizer
from app.lyrics.romanizer import (
    detect_cjk_script,
    romanize,
    romanize_bilingual_line,
    romanize_document,
    romanize_line,
)

_JA = "さようなら"
_KO = "사랑해"
_ZH = "你好世界"
_LATIN = "Yesterday all my troubles seemed so far away"
_CHORUS = "Baby you are so beautiful"
_JA_READING = "Sayounara"
_KO_READING = "Saranghae"

_LRC_JA_MIXED = (
    "[ti:Sayounara]\n"
    "[00:12.34] さようなら\n"
    "[00:20.00]\n"
    f"[00:28.00] {_CHORUS}\n"
    "[00:36.00] 사랑해"
)
_LRC_JA_MIXED_ROMANIZED = (
    "[ti:Sayounara]\n"
    f"[00:12.34] {_JA} ({_JA_READING})\n"
    "[00:20.00]\n"
    f"[00:28.00] {_CHORUS}\n"
    f"[00:36.00] {_KO} ({_KO_READING})"
)

_FAKE_READINGS = {
    romanizer.SCRIPT_JAPANESE: _JA_READING,
    romanizer.SCRIPT_KOREAN: _KO_READING,
    romanizer.SCRIPT_CHINESE: "Ni hao shi jie",
}


def _fake_romanize(text: str, script: str) -> str | None:
    """Deterministic stand-in for the optional romanization backends."""
    return _FAKE_READINGS.get(script)


@pytest.fixture
def fake_backends(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the romanization backends with fixed, dependency-free readings."""
    monkeypatch.setattr(romanizer, "romanize", _fake_romanize)


# ─── detect_cjk_script ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("さようなら", "ja"),
        ("ありがとう", "ja"),
        ("夜空を見上げれば", "ja"),
        ("사랑해", "ko"),
        ("안녕하세요", "ko"),
        ("你好世界", "zh"),
        ("月亮代表我的心", "zh"),
        (_LATIN, None),
        ("Привет мир", None),
        ("123 456 789", None),
        ("", None),
    ],
)
def test_detect_cjk_script(text: str, expected: str | None) -> None:
    """Kana → ja, hangul → ko, ideographs-only → zh, anything else → None."""
    assert detect_cjk_script(text) == expected


def test_detect_cjk_script_prefers_kana_over_ideographs() -> None:
    """A kanji-only line reads as Chinese; the same word with kana as Japanese."""
    assert detect_cjk_script("空") == "zh"
    assert detect_cjk_script("空を") == "ja"


def test_detect_cjk_script_on_lrc_document() -> None:
    """Timecodes are inert: the script comes from the line text."""
    assert detect_cjk_script("[00:12.34] さようなら") == "ja"
    assert detect_cjk_script("[00:12.34] Hello world") is None


# ─── romanize ─────────────────────────────────────────────────────────────────


def test_romanize_chinese_yields_space_separated_pinyin() -> None:
    """``pypinyin`` output is the space-joined NORMAL-style syllable list."""
    reading = romanize(_ZH, "zh")
    if reading is None:
        pytest.skip("pypinyin backend unavailable")
    assert reading == "ni hao shi jie"


def test_romanize_japanese_yields_hepburn(fake_backends: None) -> None:
    """Japanese reading via the cutlet backend is Latin Hepburn romaji."""
    assert romanize(_JA, "ja") == _JA_READING


def test_romanize_japanese_fixture_with_real_backend() -> None:
    """The installed cutlet backend produces Hepburn romaji for kana."""
    reading = romanize(_JA, "ja")
    if reading is None:
        pytest.skip("cutlet backend unavailable")
    assert reading.strip().lower() == "sayounara"
    assert reading.isascii()


def test_romanize_korean_yields_revised_romanization() -> None:
    """The koroman backend produces Revised Romanization."""
    reading = romanize(_KO, "ko")
    if reading is None:
        pytest.skip("koroman backend unavailable")
    assert reading.strip().lower() == "saranghae"
    assert reading.isascii()


def test_romanize_unknown_script_returns_none() -> None:
    """An unknown script code never raises and never romanizes."""
    assert romanize(_JA, "xx") is None


def test_romanize_empty_text_returns_none() -> None:
    """Empty or whitespace-only input yields ``None``."""
    assert romanize("", "ja") is None
    assert romanize("   ", "ja") is None


def test_missing_backend_degrades_to_none_with_one_warning(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unavailable library degrades to ``None`` and warns once per process."""
    monkeypatch.setattr(romanizer, "_warned_backends", set())
    monkeypatch.setitem(sys.modules, "pypinyin", None)

    with caplog.at_level(logging.WARNING, logger="app.lyrics.romanizer"):
        assert romanize(_ZH, "zh") is None
        assert romanize("再见", "zh") is None

    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warnings) == 1
    assert "pypinyin" in warnings[0].getMessage()


def test_failing_backend_leaves_line_unromanized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A backend that raises degrades to ``None`` without failing the line."""
    broken = types.ModuleType("koroman")

    def _boom(_text: str) -> str:
        raise RuntimeError("romanization dictionary missing")

    broken.romanize = _boom  # type: ignore[attr-defined]
    monkeypatch.setattr(romanizer, "_warned_backends", set())
    monkeypatch.setitem(sys.modules, "koroman", broken)

    assert romanize(_KO, "ko") is None
    assert romanize_line(_KO) == _KO


# ─── romanize_line ────────────────────────────────────────────────────────────


def test_romanize_line_appends_reading(fake_backends: None) -> None:
    """A CJK line becomes ``Original (Romaji)``."""
    assert romanize_line(_JA) == f"{_JA} ({_JA_READING})"
    assert romanize_line(_KO) == f"{_KO} ({_KO_READING})"


def test_romanize_line_keeps_non_cjk_untouched(fake_backends: None) -> None:
    """Latin, Cyrillic and empty lines are returned unchanged."""
    assert romanize_line(_LATIN) == _LATIN
    assert romanize_line("") == ""
    assert romanize_line("   ") == "   "


def test_romanize_line_mixed_script_is_romanized(fake_backends: None) -> None:
    """The script is detected per line, so mixed lyrics keep Latin text clean."""
    line = f"Baby {_KO} you"
    assert romanize_line(line) == f"{line} ({_KO_READING})"


# ─── romanize_bilingual_line ──────────────────────────────────────────────────


def test_romanize_bilingual_line_exact_format(fake_backends: None) -> None:
    """Bilingual lines are reassembled as ``Original (Romaji) / Translation``."""
    line = f"{_JA} / Прощай"
    assert romanize_bilingual_line(line) == f"{_JA} ({_JA_READING}) / Прощай"


def test_romanize_bilingual_line_splits_on_last_separator(
    fake_backends: None,
) -> None:
    """Originals containing ``" / "`` survive — the last separator wins."""
    line = "A / B / Прощай"
    assert romanize_bilingual_line(line) == line


def test_romanize_bilingual_line_without_separator_unchanged(
    fake_backends: None,
) -> None:
    """A line the model returned without a separator is left alone."""
    assert romanize_bilingual_line(_JA) == _JA
    assert romanize_bilingual_line("") == ""


def test_romanize_bilingual_line_with_empty_half_unchanged(
    fake_backends: None,
) -> None:
    """An empty original or translation half is never rewritten."""
    assert romanize_bilingual_line(f"{_JA} / ") == f"{_JA} / "
    assert romanize_bilingual_line(" / Прощай") == " / Прощай"


def test_romanize_bilingual_line_non_cjk_original_unchanged(
    fake_backends: None,
) -> None:
    """Non-CJK originals pass through verbatim."""
    line = "Yesterday / Вчера"
    assert romanize_bilingual_line(line) == line


# ─── romanize_document ────────────────────────────────────────────────────────


def test_romanize_document_preserves_structure(fake_backends: None) -> None:
    """Metadata headers, timecodes, instrumental and Latin lines survive."""
    result = romanize_document(_LRC_JA_MIXED)
    assert result == _LRC_JA_MIXED_ROMANIZED


def test_romanize_document_preserves_trailing_newline(fake_backends: None) -> None:
    """A trailing newline survives the per-line rewrite."""
    assert romanize_document(f"{_JA}\n") == f"{_JA} ({_JA_READING})\n"


def test_romanize_document_plain_text(fake_backends: None) -> None:
    """Plain-text blocks are rewritten line by line, blank lines included."""
    plain = f"{_JA}\n\n{_CHORUS}\n{_KO}"
    expected = f"{_JA} ({_JA_READING})\n\n{_CHORUS}\n{_KO} ({_KO_READING})"
    assert romanize_document(plain) == expected


def test_romanize_document_without_cjk_is_identical() -> None:
    """Latin-only documents are returned byte-for-byte unchanged."""
    source = "[00:12.34] Hello world\n[00:20.00] Second line\n"
    assert romanize_document(source) == source


def test_romanize_document_empty_input() -> None:
    """An empty document is returned unchanged."""
    assert romanize_document("") == ""


def test_romanize_document_multi_timestamp_line(fake_backends: None) -> None:
    """Multi-timestamp lines keep every bracket and romanize the text once."""
    source = f"[00:12.34][00:45.00] {_JA}"
    expected = f"{source} ({_JA_READING})"
    assert romanize_document(source) == expected
