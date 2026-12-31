"""The words of the wizard.

A text stands in English where it is said; ``t`` gives it in the chosen
language. The Russian texts are in :mod:`installer.russian`, those of a module
in its own ``installer.py``.
"""

from __future__ import annotations

from collections.abc import Mapping

from installer.russian import RUSSIAN

LANGUAGES = {"en": "English", "ru": "Русский"}

_state = {"language": "en"}
_texts: dict[str, dict[str, str]] = {"ru": dict(RUSSIAN)}


def use(language: str) -> None:
    """Speak this language from now on."""
    _state["language"] = language if language in LANGUAGES else "en"


def language() -> str:
    return _state["language"]


def add_russian(texts: Mapping[str, str]) -> None:
    """The Russian texts of a module."""
    _texts["ru"].update(texts)


def t(text: str, **values: object) -> str:
    """``text`` in the chosen language with its ``{places}`` filled."""
    said = _texts.get(_state["language"], {}).get(text, text)
    return said.format(**values) if values else said
