"""What the rendering tests of the core and of the modules check in every language."""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager

from aiogram.types import InlineKeyboardMarkup

from app.core.messages import MESSAGE_TEXT_LIMIT
from app.core.texts import catalogs, use_locale

LOCALES = catalogs().locales
COUNTS = (0, 1, 2, 5, 21, 1234)
ID = "9b2f6c1e" * 4
# markup in a name must never become markup of the message
NAMES = {
    "artist_name": "<b>Simon & Garfunkel",
    "album_name": "R&B </i>",
    "track_title": "<Untitled>",
}

_TAG = re.compile(r"<(/?)([a-z]+)(?: href=\"https://[^\"<>]+\")?>")
_ENTITY = re.compile(r"&(?!(?:lt|gt|amp|quot|#x?[0-9a-fA-F]+);)")


def check_html(text: str) -> None:
    """Telegram accepts ``text``: known tags, closed in order."""
    assert 0 < len(text) <= MESSAGE_TEXT_LIMIT
    assert not _ENTITY.search(text), text
    assert not re.search(r"[<>]", _TAG.sub("", text)), text
    open_tags: list[str] = []
    for closing, name in _TAG.findall(text):
        assert name in {"b", "i", "code", "pre", "a"}, text
        if closing:
            assert open_tags and open_tags.pop() == name, text
        else:
            open_tags.append(name)
    assert not open_tags, text


def labels(keyboard: InlineKeyboardMarkup) -> list[str]:
    """The texts of the buttons, which must have room next to each other."""
    for row in keyboard.inline_keyboard:
        if len(row) > 2:
            assert sum(len(button.text) for button in row) <= 40
    return [button.text for row in keyboard.inline_keyboard for button in row]


@contextmanager
def complete_texts(locale: str) -> Iterator[None]:
    """Render in ``locale``; a text it lacks or that fails is an error."""
    reported = catalogs()._reported
    reported.clear()  # what is missing is remembered once per process
    with use_locale(locale):
        yield
    assert not reported
