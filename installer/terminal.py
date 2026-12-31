"""Questions and answers on the terminal."""

from __future__ import annotations

import getpass
import os
import sys
from collections.abc import Callable, Sequence
from typing import NamedTuple

from installer.texts import t

# what is wrong with an answer, or ``None``
Check = Callable[[str], "str | None"]


class Choice(NamedTuple):
    """One line of a list; ``key`` is what the program gets."""

    key: str
    text: str


class Terminal:
    """Asks and tells; tests put their own ``read`` and ``write`` in."""

    def __init__(
        self,
        read: Callable[[str], str] = input,
        read_secret: Callable[[str], str] = getpass.getpass,
        write: Callable[[str], None] = print,
        *,
        colour: bool | None = None,
    ) -> None:
        self._read = read
        self._read_secret = read_secret
        self._write = write
        self._colour = _shows_colour() if colour is None else colour

    # ─── Telling ──────────────────────────────────────────────────────────────

    def _painted(self, code: str, text: str) -> str:
        return f"\x1b[{code}m{text}\x1b[0m" if self._colour else text

    def say(self, text: str = "") -> None:
        self._write(text)

    def heading(self, text: str) -> None:
        self._write("")
        self._write(self._painted("1;36", f"── {text} "))

    def good(self, text: str) -> None:
        self._write(self._painted("32", "✓ ") + text)

    def warn(self, text: str) -> None:
        self._write(self._painted("33", "! ") + text)

    # ─── Asking ───────────────────────────────────────────────────────────────

    def ask(
        self,
        question: str,
        default: str = "",
        *,
        check: Check | None = None,
        required: bool = False,
    ) -> str:
        """A line of text; Enter takes ``default``."""
        shown = f" [{default}]" if default else ""
        while True:
            answer = self._read(f"{question}{shown}: ").strip() or default
            problem = self._problem(answer, check, required)
            if problem is None:
                return answer
            self.warn(problem)

    def ask_secret(
        self,
        question: str,
        current: str = "",
        *,
        check: Check | None = None,
        required: bool = False,
    ) -> str:
        """A secret, never shown; Enter keeps ``current``."""
        hint = t("set, Enter keeps it") if current else t("not shown while typing")
        while True:
            answer = self._read_secret(f"{question} ({hint}): ").strip() or current
            unchanged = bool(current) and answer == current
            problem = None if unchanged else self._problem(answer, check, required)
            if problem is None:
                return answer
            self.warn(problem)

    @staticmethod
    def _problem(answer: str, check: Check | None, required: bool) -> str | None:
        if not answer:
            return t("This is needed.") if required else None
        return check(answer) if check else None

    def yes(self, question: str, default: bool = True) -> bool:
        shown = t("Y/n") if default else t("y/N")
        while True:
            answer = self._read(f"{question} [{shown}]: ").strip().casefold()
            if not answer:
                return default
            if answer in ("y", "yes", "д", "да"):
                return True
            if answer in ("n", "no", "н", "нет"):
                return False

    def choose(
        self, question: str, choices: Sequence[Choice], default: str = ""
    ) -> str:
        """One of the choices, by its number."""
        keys = [choice.key for choice in choices]
        self._write(question)
        for number, choice in enumerate(choices, 1):
            self._write(f"  {number}. {choice.text}")
        preset = str(keys.index(default) + 1) if default in keys else "1"
        while True:
            answer = self._read(f"{t('Number')} [{preset}]: ").strip() or preset
            if answer.isdecimal() and 1 <= int(answer) <= len(keys):
                return keys[int(answer) - 1]

    def choose_some(
        self, question: str, choices: Sequence[Choice], chosen: Sequence[str]
    ) -> list[str]:
        """Any of the choices; a number switches one on or off."""
        now = [choice.key for choice in choices if choice.key in chosen]
        while True:
            self._write(question)
            for number, choice in enumerate(choices, 1):
                mark = "x" if choice.key in now else " "
                self._write(f"  [{mark}] {number}. {choice.text}")
            answer = self._read(
                t("Numbers to switch, Enter when it is right") + ": "
            ).strip()
            if not answer:
                return now
            for part in answer.replace(",", " ").split():
                if part.isdecimal() and 1 <= int(part) <= len(choices):
                    key = choices[int(part) - 1].key
                    now = [k for k in now if k != key] if key in now else [*now, key]
            now = [choice.key for choice in choices if choice.key in now]


def _shows_colour() -> bool:
    return (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and (os.name != "nt" or bool(os.environ.get("WT_SESSION")))
    )
