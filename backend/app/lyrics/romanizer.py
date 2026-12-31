"""CJK romanization for lyric lines (pypinyin / cutlet / koroman).

Pure text utilities with no I/O and no LLM calls. Script detection is
content-based (Unicode ranges), which is more reliable than a detected language
code for mixed-script lyrics, and romanization delegates to one optional
third-party backend per script:

| Script | Backend | Output |
|---|---|---|
| ``zh`` | ``pypinyin`` | space-separated pinyin syllables |
| ``ja`` | ``cutlet`` (Hepburn, on top of ``fugashi`` + ``unidic-lite``) | Hepburn romaji |
| ``ko`` | ``koroman`` | Revised Romanization |

Every backend is imported lazily and independently: a missing library (or a
runtime failure inside one) degrades to ``None`` with a single WARNING per
process, so lyrics keep flowing in the scripts that can still be romanized.
The module never raises.

Romanization is embedded INTO the lyric lines the pipeline already writes —
``Original (Romaji)`` for untranslated lines, ``Original (Romaji) /
Translation`` for bilingual ones. A track therefore keeps exactly ONE lyrics
file: no sidecar transliteration document is ever created. ``translated``
output carries no original text and is never romanized.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable

from app.lyrics.lrc import TIMESTAMP_RE

logger = logging.getLogger(__name__)

SCRIPT_CHINESE = "zh"
SCRIPT_JAPANESE = "ja"
SCRIPT_KOREAN = "ko"

#: Separator the bilingual output format mandates between the two halves of a
#: lyric line. Shared with the translator that assembles the LLM output.
BILINGUAL_SEPARATOR = " / "

# Unicode script ranges: kana (incl. the long vowel mark) identifies Japanese,
# hangul Korean, and hanzi-only text Chinese.
_KANA_RE = re.compile(r"[\u3040-\u30ff]")
_HANGUL_RE = re.compile(r"[\uac00-\ud7af]")
_IDEOGRAPH_RE = re.compile(r"[\u4e00-\u9fff]")

# Leading timestamp of a lyric line: [mm:ss], [mm:ss.x], [mm:ss.xx],
# [mm:ss.xxx]. The fractional separator may be "." (common) or ":" (legacy).

# A whole-line metadata header such as [ti:Title]. The key must not start with
# a digit so bare timecodes are never mistaken for metadata headers.
_METADATA_LINE_RE = re.compile(r"\[(?!\d)[^\]:]+:[^\]]*\]")

# Human-readable package backing each script — used in the degradation warning.
_BACKEND_PACKAGES: dict[str, str] = {
    SCRIPT_CHINESE: "pypinyin",
    SCRIPT_JAPANESE: "cutlet",
    SCRIPT_KOREAN: "koroman",
}

# Backends already reported as unusable: one WARNING per process, not one per
# lyric line of a whole album.
_warned_backends: set[str] = set()


def detect_cjk_script(text: str) -> str | None:
    """Return the CJK script of ``text``: ``"ja"``, ``"ko"``, ``"zh"`` or ``None``.

    Kana anywhere in the line marks it Japanese, then hangul Korean, and a line
    carrying only ideographs Chinese. Latin, Cyrillic, digits and empty input
    yield ``None`` — there is nothing to romanize.
    """
    if not text:
        return None
    if _KANA_RE.search(text):
        return SCRIPT_JAPANESE
    if _HANGUL_RE.search(text):
        return SCRIPT_KOREAN
    if _IDEOGRAPH_RE.search(text):
        return SCRIPT_CHINESE
    return None


def romanize(text: str, script: str) -> str | None:
    """Return the Latin reading of ``text`` for ``script``, or ``None``.

    ``None`` is returned for empty input, an unknown script, and an unavailable
    or failing backend — the caller then keeps the line unromanized instead of
    failing the track.
    """
    if not text.strip():
        return None
    backend = _BACKENDS.get(script)
    if backend is None:
        logger.debug("romanization skipped: unknown script %r", script)
        return None
    return backend(text)


def romanize_line(text: str) -> str:
    """Return ``text`` with its reading appended as ``Original (Romaji)``.

    Lines without CJK content and empty lines are returned unchanged; a failing
    backend leaves the line unromanized.
    """
    stripped = text.strip()
    if not stripped:
        return text
    script = detect_cjk_script(stripped)
    if script is None:
        return text
    reading = romanize(stripped, script)
    if reading is None or not reading.strip():
        return text
    return f"{stripped} ({reading.strip()})"


def romanize_bilingual_line(line: str) -> str:
    """Return a bilingual line as ``Original (Romaji) / Translation``.

    The split uses the LAST separator so originals containing ``" / "`` survive.
    A line without the separator, with an empty half, or whose original carries
    no CJK is returned unchanged.
    """
    stripped = line.strip()
    if BILINGUAL_SEPARATOR not in stripped:
        return line
    original, _, translation = stripped.rpartition(BILINGUAL_SEPARATOR)
    original = original.strip()
    translation = translation.strip()
    if not original or not translation:
        return line
    return f"{romanize_line(original)}{BILINGUAL_SEPARATOR}{translation}"


def romanize_document(text: str) -> str:
    """Return an untranslated lyrics document with every CJK line romanized.

    Handles both kinds written by the pipeline: a synced LRC document (leading
    timecodes are preserved and never romanized) and a plain-text block. The
    line structure, metadata headers, timecode-only (instrumental) lines and
    empty lines survive verbatim; only the text of CJK lines changes.
    """
    if not text:
        return text
    return "\n".join(_romanize_document_line(line) for line in text.split("\n"))


def _romanize_document_line(line: str) -> str:
    """Romanize one raw document line, preserving its timecode prefix."""
    stripped = line.strip()
    if not stripped or _METADATA_LINE_RE.fullmatch(stripped):
        return line
    position = 0
    while match := TIMESTAMP_RE.match(stripped, position):
        position = match.end()
    if position == 0:
        return romanize_line(stripped)
    text = stripped[position:].strip()
    if not text:
        return stripped
    return f"{stripped[:position]} {romanize_line(text)}"


def _romanize_chinese(text: str) -> str | None:
    """Romanize Chinese text as space-separated pinyin syllables."""
    try:
        from pypinyin import Style, lazy_pinyin

        return " ".join(lazy_pinyin(text, style=Style.NORMAL))
    except Exception as error:  # noqa: BLE001 - a backend failure degrades to None
        _warn_backend_failure(SCRIPT_CHINESE, error)
        return None


_cutlet_instance = None


def _get_cutlet():
    global _cutlet_instance
    if _cutlet_instance is None:
        from cutlet import Cutlet

        _cutlet_instance = Cutlet()
    return _cutlet_instance


def _romanize_japanese(text: str) -> str | None:
    try:
        return _get_cutlet().romaji(text)
    except Exception as error:
        _warn_backend_failure(SCRIPT_JAPANESE, error)
        return None


def _romanize_korean(text: str) -> str | None:
    """Romanize Korean text to Revised Romanization."""
    try:
        from koroman import romanize as koroman_romanize

        return koroman_romanize(text)
    except Exception as error:  # noqa: BLE001 - a backend failure degrades to None
        _warn_backend_failure(SCRIPT_KOREAN, error)
        return None


_BACKENDS: dict[str, Callable[[str], str | None]] = {
    SCRIPT_CHINESE: _romanize_chinese,
    SCRIPT_JAPANESE: _romanize_japanese,
    SCRIPT_KOREAN: _romanize_korean,
}


def _warn_backend_failure(script: str, error: Exception) -> None:
    """Log an unusable romanization backend once per process."""
    package = _BACKEND_PACKAGES.get(script, script)
    if package in _warned_backends:
        return
    _warned_backends.add(package)
    logger.warning(
        "CJK romanization backend %r is unavailable (%s); %s lines stay unromanized",
        package,
        error,
        script,
    )
