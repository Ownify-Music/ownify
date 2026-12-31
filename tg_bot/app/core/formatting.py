"""Numbers, sizes, times and language names in the user's language.

Every function formats for the locale of :func:`app.core.texts.use_locale`;
the names and rules come from CLDR through Babel. A number inside a message
is passed to the message itself (``count=11``) and needs nothing from here.
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache

from babel import Locale
from babel.dates import format_date
from babel.numbers import format_currency, format_decimal, format_percent
from babel.units import format_unit

from app.core.texts import current_locale

_SIZE_UNITS = (
    "digital-byte",
    "digital-kilobyte",
    "digital-megabyte",
    "digital-gigabyte",
    "digital-terabyte",
)
_STEP = 1024


@lru_cache
def _babel_locale(locale: str) -> Locale:
    return Locale.parse(locale, sep="-")


def short_date(moment: datetime) -> str:
    """The day of ``moment`` ("Jan 10, 2026")."""
    return format_date(moment, format="medium", locale=_babel_locale(current_locale()))


def file_size(size: int) -> str:
    """A number of bytes in the largest fitting unit ("1.4 GB")."""
    value = float(size)
    index = 0
    while value >= _STEP and index < len(_SIZE_UNITS) - 1:
        value /= _STEP
        index += 1
    # one decimal below ten, whole numbers above; bytes are always whole
    pattern = "#,##0.#" if value < 10 and index else "#,##0"
    return format_unit(
        value,
        _SIZE_UNITS[index],
        length="short",
        format=pattern,
        locale=_babel_locale(current_locale()),
    )


def number(value: int) -> str:
    """A whole number as the language writes it ("20,000")."""
    return format_decimal(value, locale=_babel_locale(current_locale()))


def money(value: float) -> str:
    """Dollars: "$1.25"; less than a cent shows its first digits: "$0.0041"."""
    small = 0 < value < 0.01
    return format_currency(
        float(f"{value:.2g}") if small else value,
        "USD",
        locale=_babel_locale(current_locale()),
        decimal_quantization=not small,
    )


def percent(share: float) -> str:
    """A share of one, in whole percent (0.3 → "30%", in Turkish "%30")."""
    return format_percent(
        round(share, 2), format=None, locale=_babel_locale(current_locale())
    )


def duration(seconds: float) -> str:
    """A playing time ("3:07", "1:02:03"); written alike in every language."""
    minutes, rest = divmod(max(round(seconds), 0), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{rest:02d}"
    return f"{minutes}:{rest:02d}"


def language_name(code: str) -> str:
    """The name of a language ("ja" → "Japanese"); an unknown code as it is."""
    names = _babel_locale(current_locale()).languages
    return names.get(code.replace("-", "_"), code)
