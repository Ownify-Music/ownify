"""Sizes, times and names of languages in the user's language."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from app.core.formatting import (
    duration,
    file_size,
    language_name,
    percent,
    short_date,
)

NOW = datetime(2026, 1, 10, 12, tzinfo=UTC)


def test_file_size(locale: Callable[[str], None]) -> None:
    assert file_size(1536) == "1.5 kB"
    assert file_size(300 * 1024**2) == "300 MB"
    locale("ru")
    assert file_size(int(1.4 * 1024**3)).replace("\u00a0", " ") == "1,4 ГБ"


def test_duration() -> None:
    assert duration(187) == "3:07"
    assert duration(3723.4) == "1:02:03"
    assert duration(-1) == "0:00"


def test_language_name(locale: Callable[[str], None]) -> None:
    assert language_name("ja") == "Japanese"
    locale("ru")
    assert language_name("ja") == "японский"
    assert language_name("xx") == "xx"


def test_short_date(locale: Callable[[str], None]) -> None:
    assert short_date(NOW) == "Jan 10, 2026"
    locale("ru")
    assert short_date(NOW).startswith("10 янв. 2026")


def test_percent(locale: Callable[[str], None]) -> None:
    assert percent(0.3) == "30%"
    assert percent(1) == "100%"
    locale("tr")
    assert percent(0.3) == "%30"
