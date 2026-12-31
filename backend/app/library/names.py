"""Name folding and transliteration for matching across catalogs.

Tags and catalogs spell the same band differently — ``Мещера``,
``Meschera``, ``Meshchera``. Matching
compares *variants*: the folded name plus its spellings in the other script.

- :func:`fold`: :func:`normalize` (accents
  dropped, case-folded, punctuation collapsed), ``ё`` → ``е``, a leading
  English ``the`` dropped.
- :func:`variants`: for Cyrillic, Latin forms from an own table of the
  spellings bands actually use (``щ`` → ``sch`` / ``shch`` / ``sh``, ``х`` →
  ``kh`` / ``h``…); for Latin, one Cyrillic form read greedily
  (``sch`` → ``щ``, ``zh`` → ``ж``…). At most :data:`MAX_VARIANTS`,
  deterministic. ``cyrtranslit`` 1.2.0 was evaluated and not used: its
  GOST-style output (``Meshhera``, ``CZoj``; ``Meschera`` → ``Месчера``) is
  not how bands are spelled.
- :func:`names_match`: equal variants (also through known aliases), or — for
  artists only — a close spelling (``difflib`` ratio ≥ 0.92). Titles never
  match fuzzily: ``Part I`` and ``Part II`` are different releases.

All functions are pure.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from difflib import SequenceMatcher
from functools import lru_cache
from itertools import product

_NON_ALNUM = re.compile(r"[^\w]+|_+")
MAX_VARIANTS = 8
FUZZY_RATIO = 0.92
_CYRILLIC = re.compile(r"[а-яё]")
_LATIN = re.compile(r"[a-z]")

# Cyrillic letter → its Latin spellings, the most common first.
_TO_LATIN: dict[str, tuple[str, ...]] = {
    "а": ("a",), "б": ("b",), "в": ("v",), "г": ("g",), "д": ("d",),
    "е": ("e",), "ж": ("zh", "j"), "з": ("z",), "и": ("i",),
    "й": ("y", "i", "j"), "к": ("k",), "л": ("l",), "м": ("m",), "н": ("n",),
    "о": ("o",), "п": ("p",), "р": ("r",), "с": ("s",), "т": ("t",),
    "у": ("u",), "ф": ("f",), "х": ("kh", "h"), "ц": ("ts", "c"),
    "ч": ("ch",), "ш": ("sh",), "щ": ("sch", "shch", "sh"), "ъ": ("",),
    "ы": ("y",), "ь": ("",), "э": ("e",), "ю": ("yu", "ju"), "я": ("ya", "ja"),
}  # fmt: skip

# Latin sequences → Cyrillic, longest first (read greedily).
_TO_CYRILLIC: tuple[tuple[str, str], ...] = (
    ("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"),
    ("ch", "ч"), ("sh", "ш"), ("yu", "ю"), ("ju", "ю"), ("ya", "я"),
    ("ja", "я"), ("yo", "ё"), ("a", "а"), ("b", "б"), ("c", "к"), ("d", "д"),
    ("e", "е"), ("f", "ф"), ("g", "г"), ("h", "х"), ("i", "и"), ("j", "й"),
    ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"), ("o", "о"), ("p", "п"),
    ("q", "к"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("v", "в"),
    ("w", "в"), ("x", "кс"), ("y", "ы"), ("z", "з"),
)  # fmt: skip


# Cyrillic letters that are letters of their own, not accented ones: NFKD
# would turn "й" into "и" ("Цой" → "цои") and lose the transliteration.
_KEEP = frozenset("йЙ")


def normalize(text: object) -> str:
    """Lower-case, accent-free, punctuation-free form of ``text``."""
    if not text:
        return ""
    stripped = str(text)
    if not stripped.isascii():
        stripped = "".join(
            ch if ch in _KEEP else _without_marks(ch)
            for ch in unicodedata.normalize("NFC", stripped)
        )
    folded = stripped.casefold().replace("&", " and ")
    return _NON_ALNUM.sub(" ", folded).strip()


def _without_marks(ch: str) -> str:
    decomposed = unicodedata.normalize("NFKD", ch)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def fold(name: object) -> str:
    """The comparable form of a name (``The Kino`` → ``kino``, ``Ёлка`` → ``елка``)."""
    folded = normalize(name).replace("ё", "е")
    return folded[4:] if folded.startswith("the ") else folded


def is_cyrillic(text: str) -> bool:
    return bool(_CYRILLIC.search(text.casefold()))


def is_latin(text: str) -> bool:
    return bool(_LATIN.search(text.casefold()))


@lru_cache(maxsize=4096)
def variants(name: object) -> tuple[str, ...]:
    """The folded name and its spellings in the other script (≤ 8)."""
    folded = fold(name)
    if not folded:
        return ()
    found = [folded]
    if is_cyrillic(folded):
        found.extend(_latin_forms(folded))
    elif is_latin(folded):
        found.append(fold(to_cyrillic(folded)))
    return tuple(dict.fromkeys(v for v in found if v))[:MAX_VARIANTS]


def _latin_forms(text: str) -> list[str]:
    """The most common spelling first, then one ambiguous letter changed at a time,
    then every combination — capped, so the order stays deterministic."""
    options = [_TO_LATIN.get(ch, (ch,)) for ch in text]
    first = "".join(o[0] for o in options)
    forms = [first]
    for index, choices in enumerate(options):
        for alternative in choices[1:]:
            forms.append(
                "".join(
                    alternative if i == index else o[0] for i, o in enumerate(options)
                )
            )
    if len(forms) < MAX_VARIANTS:
        ambiguous = sum(len(o) > 1 for o in options)
        if ambiguous <= 4:
            forms.extend("".join(p) for p in product(*options))
    return [fold(f) for f in forms]


_LATIN_SEQUENCES = re.compile("|".join(latin for latin, _ in _TO_CYRILLIC))
_CYRILLIC_OF = dict(_TO_CYRILLIC)


def to_cyrillic(text: str) -> str:
    """The Latin letters of a folded text read as Cyrillic, longest match first."""
    return _LATIN_SEQUENCES.sub(lambda found: _CYRILLIC_OF[found.group()], text)


def transliterated(query: str) -> str | None:
    """The query in the other script (most common spelling), ``None`` if unchanged."""
    forms = variants(query)
    return forms[1] if len(forms) > 1 else None


def names_match(
    left: object,
    right: object,
    *,
    fuzzy: bool = False,
    aliases: Iterable[str] = (),
) -> bool:
    """Whether two names are the same name, possibly spelled in another script.

    ``aliases`` are extra known names of ``left`` (aliases an extension knows).
    ``fuzzy`` also accepts a close spelling (artists, not titles).
    """
    right_forms = set(variants(right))
    if not right_forms:
        return False
    left_forms = set(variants(left))
    for alias in aliases:
        left_forms.update(variants(alias))
    if not left_forms:
        return False
    if left_forms & right_forms:
        return True
    if not fuzzy:
        return False
    return any(
        SequenceMatcher(None, a, b).ratio() >= FUZZY_RATIO
        for a in left_forms
        for b in right_forms
        if min(len(a), len(b)) >= 4
    )
