"""Source-language detection and instrumental-content checks for lyrics.

Pure text utilities built on the ``langdetect`` library (ISO 639-1 codes).
``DetectorFactory.seed = 0`` is pinned at import time so repeated runs over
the same lyrics always yield the same code.

The module never raises: every failure mode (empty input, too little
signal, an unparsable text) degrades to ``None`` and the caller proceeds
with the normal translation flow. Detection input is the raw fetched
lyrics — synced LRC documents have their timecodes stripped internally, so
timecode-only content naturally yields ``None`` (no detectable text).

``is_instrumental_text`` classifies lyrics that carry no translatable
content at all (every line empty or whitespace) so the pipeline can mark
such tracks ``instrumental`` instead of ``not_found``.

``normalize_language_code`` maps a configured or requested target language
onto the ISO 639-1 code the detector returns (lower case, common country-
code mix-ups such as ``jp`` → ``ja``), so the same-language check and the
prompt's language map both recognise it.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from langdetect import DetectorFactory, detect
from langdetect.lang_detect_exception import LangDetectException

from app.lyrics.lrc import TIMESTAMP_RE
from app.lyrics.prompts import LANGUAGE_MAP

logger = logging.getLogger(__name__)

# Deterministic detection: langdetect is stochastic by default; a fixed
# seed makes repeated runs over identical lyrics reproducible.
DetectorFactory.seed = 0

# Lyrics shorter than this many non-whitespace characters carry too little
# signal for a reliable detection — the caller proceeds without a code.
_MIN_DETECT_CHARS = 40

# Leading timestamp of a lyric line: [mm:ss], [mm:ss.x], [mm:ss.xx],
# [mm:ss.xxx]. The fractional separator may be "." (common) or ":" (legacy).


def _detectable_text(text: str) -> str:
    """Join the non-empty, timecode-stripped lines of a lyrics document."""
    lines: list[str] = []
    for raw_line in text.splitlines():
        stripped = TIMESTAMP_RE.sub("", raw_line).strip()
        if stripped:
            lines.append(stripped)
    return " ".join(lines)


def detect_language(text: str) -> str | None:
    """Return the ISO 639-1 code of the dominant language, or ``None``.

    Args:
        text: Raw fetched lyrics — a synced LRC document (timecodes are
            stripped internally) or plain text.

    Invariants:
        - Timecode-only content yields ``None`` (nothing left to detect).
        - Fewer than ``_MIN_DETECT_CHARS`` non-whitespace characters yields
          ``None`` (too little signal; the caller translates normally).
        - ``LangDetectException`` (no features, unparsable) yields ``None``
          logged at DEBUG — detection failure never blocks translation.
    """
    if not text:
        return None
    joined = _detectable_text(text)
    if len("".join(joined.split())) < _MIN_DETECT_CHARS:
        logger.debug("language detection skipped: under %d chars", _MIN_DETECT_CHARS)
        return None
    try:
        code = detect(joined)
    except LangDetectException as error:
        logger.debug("language detection failed: %s", error)
        return None
    code = _DETECTOR_CODES.get(code, code)
    corrected = _cyrillic_correction(code, joined)
    if corrected != code:
        logger.debug(
            "language detection: %s corrected to %s by its letters", code, corrected
        )
    else:
        logger.debug("language detection result: %s", code)
    return corrected


# langdetect tells the scripts of Chinese apart; ISO 639-1 has one code.
_DETECTOR_CODES = {"zh-cn": "zh", "zh-tw": "zh"}

# langdetect confuses the Cyrillic languages on short song texts (a Russian
# song read as Bulgarian, a Ukrainian one as Russian). Letters only one of them uses settle it: ы, э and ё
# are Russian (not Bulgarian, Macedonian or Ukrainian), і, ї, є and ґ are
# Ukrainian.
_RUSSIAN_ONLY = frozenset("ыэёЫЭЁ")
_UKRAINIAN_ONLY = frozenset("іїєґІЇЄҐ")
_CONFUSED_CYRILLIC = frozenset({"bg", "mk", "ru"})


def _cyrillic_correction(code: str, text: str) -> str:
    """``code`` corrected where the text's letters contradict it."""
    if code not in _CONFUSED_CYRILLIC:
        return code
    letters = set(text)
    if letters & _RUSSIAN_ONLY:
        return "ru"
    if letters & _UKRAINIAN_ONLY:
        return "uk"
    return code


def is_instrumental_text(lines: Sequence[str]) -> bool:
    """Return ``True`` when the lyric lines carry no translatable content.

    A track is instrumental when every line is empty or whitespace-only —
    typically a timecode-only LRC document or a whitespace-only plain-text
    fetch. An empty sequence counts as instrumental too: there is nothing
    to translate.
    """
    return all(not line.strip() for line in lines)


# Country codes and names commonly typed instead of the ISO 639-1 code.
_LANGUAGE_ALIASES: dict[str, str] = {
    "jp": "ja",
    "kr": "ko",
    "cn": "zh",
    "ua": "uk",
    "gr": "el",
    "cz": "cs",
    "dk": "da",
    "se": "sv",
    # names the prompt says more precisely
    "chinese": "zh",
    "portuguese": "pt",
}


# English language name (lower case) -> ISO 639-1 code.
_NAME_TO_CODE: dict[str, str] = {
    name.lower(): code for code, name in LANGUAGE_MAP.items()
}


def normalize_language_code(code: str) -> str:
    """Lower-case ``code`` and map it to an ISO 639-1 code where possible.

    Country-code mix-ups (``jp`` → ``ja``) and English language names
    (``Russian`` → ``ru``, from the prompt's language map) both resolve, so
    the same-language check also works for a target configured by name.
    Unknown values pass through (lower-cased): the prompt then names them
    verbatim, as before.
    """
    lowered = code.strip().lower()
    if lowered in _LANGUAGE_ALIASES:
        return _LANGUAGE_ALIASES[lowered]
    return _NAME_TO_CODE.get(lowered, lowered)
