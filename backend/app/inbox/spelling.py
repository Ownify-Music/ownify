"""Is a tag a name at all, and is it spelled as it was meant?

Old taggers left two kinds of damage: placeholders (``Track 01``,
``Unknown Artist``) and Cyrillic written in Windows-1251 but marked as
Latin-1, which reads ``Êèíî`` instead of ``Кино``.
"""

from __future__ import annotations

import re

_PLACEHOLDER = re.compile(
    r"""^(?:
        (?:audio[\s_-]*)?(?:track|титул|дорожка|трек|titel|piste|pista|faixa)
            [\s_#№-]*\d+
        | [\[<(]?(?:unknown|неизвест\w*)
            (?:[\s_-]*(?:artist|album|title|исполнител\w*|артист|альбом\w*|названи\w*))?
            [\]>)]?
        | [\W\d_]*
    )$""",
    re.IGNORECASE | re.VERBOSE,
)
_WORD = re.compile(r"[^\W\d_]+")


def _is_high(char: str) -> bool:
    """A letter a Cyrillic one of Windows-1251 turns into (``À``–``ÿ``, ``¸¨``)."""
    return "\u00c0" <= char <= "\u00ff" or char in "\u00b8\u00a8"


def repaired(text: str) -> str:
    """Cyrillic read as Latin-1 put right; any other text as it is.

    Words of Western languages have an accent here and there, broken Cyrillic
    has nothing else: only a text whose words consist of such letters changes.
    """
    high = sum(map(_is_high, text))
    if high < 3 or any(ord(char) > 0xFF for char in text):
        return text
    words = _WORD.findall(text.replace("\u00b8", "\u00e5").replace("\u00a8", "\u00c5"))
    broken = [word for word in words if all(map(_is_high, word))]
    if sum(map(len, broken)) < 0.8 * high or max(map(len, broken), default=0) < 3:
        return text
    try:
        return text.encode("latin-1").decode("cp1251")
    except UnicodeError:
        return text


def is_placeholder(text: str) -> bool:
    """Whether a value only says that nobody knew it."""
    return _PLACEHOLDER.match(text.strip()) is not None


def usable(text: str | None, *, title: bool = False) -> str | None:
    """The value as a name, or ``None`` when it is none.

    A number may be the ``title`` of a song or an album (``1979``).
    """
    if not text:
        return None
    value = " ".join(repaired(text).split())
    if title and any(char.isalnum() for char in value) and value.isdigit():
        return value
    return None if is_placeholder(value) else value
