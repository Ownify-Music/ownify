"""What the container says, in the languages of the interface."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

_FILE = Path(__file__).with_name("texts.json")


@cache
def catalog() -> dict[str, dict[str, str]]:
    """Text id → locale → text."""
    return json.loads(_FILE.read_text(encoding="utf-8"))


def text(text_id: str, locale: str) -> str:
    """The text in ``locale``, or in English."""
    versions = catalog()[text_id]
    return versions.get(locale) or versions["en"]
