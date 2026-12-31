"""Unit tests for source-language detection and instrumental classification."""

from __future__ import annotations

import pytest

from app.lyrics.language import detect_language, is_instrumental_text
from app.lyrics.lrc import parse_lrc

_EN = (
    "Yesterday all my troubles seemed so far away, now it looks as though "
    "they're here to stay. Oh, I believe in yesterday."
)
_RU = (
    "Подмосковные вечера неспешны и тихи, река движется медленно, и над "
    "водой разносится песня о родных краях."
)
_JA = (
    "夜空を見上げれば星が瞬いていて、風は静かに街を渡っていく。"
    "この瞬間が永遠に続けばいいと思う。"
)
_LRC_EN = (
    "[00:12.34]Yesterday all my troubles seemed so far away\n"
    "[00:20.00]Now it looks as though they're here to stay\n"
    "[00:28.00]Oh I believe in yesterday"
)
_TIMECODE_ONLY = "[00:12.34]\n[00:20.00]\n[00:28.00]"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_EN, "en"),
        (_RU, "ru"),
        (_JA, "ja"),
    ],
)
def test_detect_language_known_languages(text: str, expected: str) -> None:
    """English / Russian / Japanese fixtures yield the correct ISO codes."""
    assert detect_language(text) == expected


def test_detect_language_synced_lrc_strips_timecodes() -> None:
    """Synced LRC documents are detected after timecode stripping."""
    assert detect_language(_LRC_EN) == "en"


def test_detect_language_timecode_only_returns_none() -> None:
    """Timecode-only LRC content yields ``None`` (nothing left to detect)."""
    assert detect_language(_TIMECODE_ONLY) is None


def test_detect_language_empty_returns_none() -> None:
    """Empty input yields ``None`` without raising."""
    assert detect_language("") is None


def test_detect_language_short_text_returns_none() -> None:
    """Text under the 40-character guard yields ``None``."""
    assert detect_language("Hello world") is None


def test_detect_language_whitespace_only_returns_none() -> None:
    """Whitespace-only input yields ``None`` without raising."""
    assert detect_language("   \n\t  ") is None


def test_detect_language_never_raises_on_unparsable() -> None:
    """Unparsable input (no features) degrades to ``None``."""
    assert detect_language("1234567890 " * 10) is None


def test_detect_language_is_deterministic() -> None:
    """Repeated runs over identical lyrics yield the same code (seed = 0)."""
    assert detect_language(_EN) == detect_language(_EN)


# ─── is_instrumental_text ─────────────────────────────────────────────────────


def test_is_instrumental_text_all_lines_blank() -> None:
    """Every line empty or whitespace-only → instrumental."""
    assert is_instrumental_text(["", "   ", "\t", ""]) is True


def test_is_instrumental_text_empty_sequence() -> None:
    """An empty line sequence carries nothing to translate → instrumental."""
    assert is_instrumental_text([]) is True


def test_is_instrumental_text_with_content() -> None:
    """Any non-blank line means there is content to translate."""
    assert is_instrumental_text(["", "hello world"]) is False


def test_is_instrumental_text_timecode_only_lrc_lines() -> None:
    """Parsed timecode-only LRC yields only empty texts → instrumental."""
    lines = [line.text for line in parse_lrc(_TIMECODE_ONLY)]
    assert lines and is_instrumental_text(lines) is True


def test_is_instrumental_text_real_lrc_lines() -> None:
    """A parsed LRC with lyric text is not instrumental."""
    lines = [line.text for line in parse_lrc(_LRC_EN)]
    assert is_instrumental_text(lines) is False


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ja", "ja"),
        ("jp", "ja"),
        (" JP ", "ja"),
        ("kr", "ko"),
        ("cn", "zh"),
        ("ua", "uk"),
        ("RU", "ru"),
        ("pt-br", "pt-br"),
        ("Russian", "ru"),
        (" japanese ", "ja"),
        ("Norwegian Bokmål", "nb"),
        ("Chinese", "zh"),
        ("Simplified Chinese", "zh"),
        ("Portuguese", "pt"),
        ("Brazilian Portuguese", "pt"),
        ("Klingon", "klingon"),
    ],
)
def test_normalize_language_code(raw: str, expected: str) -> None:
    from app.lyrics.language import normalize_language_code

    assert normalize_language_code(raw) == expected


def test_a_russian_text_read_as_bulgarian_is_corrected(monkeypatch) -> None:
    import app.lyrics.language as language

    monkeypatch.setattr(language, "detect", lambda _text: "bg")
    russian = "Мы были молоды, и этот город ещё не спал до утра, и всё было впереди"
    bulgarian = (
        "Ние бяхме млади и този град още не спеше до сутринта, всичко беше пред нас"
    )
    ukrainian = "Ми були молоді, і це місто ще не спало до ранку, і все було попереду"

    assert language.detect_language(russian) == "ru"
    assert language.detect_language(bulgarian) == "bg"
    assert language.detect_language(ukrainian) == "uk"


def test_a_ukrainian_text_read_as_russian_is_corrected(monkeypatch) -> None:
    import app.lyrics.language as language

    monkeypatch.setattr(language, "detect", lambda _text: "ru")
    ukrainian = "Ми були молоді, і це місто ще не спало до ранку, і все було попереду"
    belarusian = "Мы былі маладыя, і гэты горад яшчэ не спаў да раніцы, і ўсё было"

    assert language.detect_language(ukrainian) == "uk"
    assert language.detect_language(belarusian) == "ru"


@pytest.mark.parametrize("detected", ["zh-cn", "zh-tw"])
def test_chinese_has_one_code(monkeypatch, detected: str) -> None:
    import app.lyrics.language as language

    monkeypatch.setattr(language, "detect", lambda _text: detected)

    assert language.detect_language("夜空中最亮的星能否听清那仰望的人" * 4) == "zh"


def test_other_codes_are_left_alone(monkeypatch) -> None:
    import app.lyrics.language as language

    monkeypatch.setattr(language, "detect", lambda _text: "sr")
    text = "Мы были молоды, и этот город ещё не спал до утра, и всё было впереди"

    assert language.detect_language(text) == "sr"
