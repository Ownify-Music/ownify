"""Mini App styles: directions follow the text, colours come from the tokens.

The Mini App runs in left-to-right and right-to-left languages and in a light
and a dark theme. A component therefore never names a physical side
(``ml-2``, ``left-0``, ``text-right``, ``marginLeft``) but a logical one
(``ms-2``, ``start-0``, ``text-end``, ``marginInlineStart``), and never a
colour of its own (``#fff``, ``rgb(…)``, a ``dark:`` variant, a variable of
Telegram's theme) but a token of ``mini_app/src/styles.css``.

The script reads the ``.ts``, ``.tsx`` and ``.css`` files of
``mini_app/src/`` and of every module's ``extensions/<name>/mini_app/``,
prints one ``file:line: message`` per problem and exits with ``1`` when there
is one. Comments and tests are not read; ``styles.css``, where the tokens
are defined, may hold colours. Standard library only, run from the
repository root: ``python scripts/check_logical_css.py``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import NamedTuple

APP = "mini_app/src"
# copies of the modules' parts, made by the build; the originals are checked
COPIES = "mini_app/src/extensions"
MODULES = "extensions"
TOKENS = "mini_app/src/styles.css"
SUFFIXES = frozenset({".ts", ".tsx", ".css"})

# a utility starts after a space, a quote or a variant (`hover:`, `!`, `-`)
_START = r"(?<![\w-])-?"
_VALUE = r"(?:\d|\[|\(|px\b|auto\b|full\b)"
_COMMENT = re.compile(r"/\*.*?\*/|(?<![:\w])//[^\n]*", re.DOTALL)

_DIRECTIONS = (
    re.compile(_START + rf"(?:scroll-)?[mp][lr]-{_VALUE}[^\s'\"`]*"),
    re.compile(_START + rf"(?:left|right)-{_VALUE}[^\s'\"`]*"),
    re.compile(_START + r"(?:text|float|clear)-(?:left|right)\b(?!-)"),
    re.compile(_START + r"border-[lr](?![\w])[^\s'\"`]*"),
    re.compile(_START + r"rounded-(?:l|r|tl|tr|bl|br)(?![\w])[^\s'\"`]*"),
    re.compile(r"\b(?:margin|padding|border)(?:Left|Right)\w*"),
    re.compile(r"\b(?:margin|padding|border)-(?:left|right)\b[\w-]*"),
    re.compile(r"\btext-?[aA]lign:\s*['\"]?(?:left|right)\b"),
    re.compile(r"(?<![\w-])(?:left|right):\s*(?:['\"`]?-?\d|['\"`]|auto\b|var\()"),
)
_COLOURS = (
    re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b"),
    re.compile(r"\b(?:rgba?|hsla?|oklch|oklab)\([^)\n]*\)?"),
)
_THEMES = (
    re.compile(r"(?<![\w-])dark:[\w\[-][^\s'\"`]*"),
    re.compile(r"--tg-(?:theme-)?[\w-]*color\b"),
)


class Problem(NamedTuple):
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def _without_comments(text: str) -> str:
    """The text with comments blanked; lines keep their numbers."""
    return _COMMENT.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)


def check_file(rel_path: str, text: str) -> list[Problem]:
    """Every physical direction and every own colour of one file."""
    rules = [
        (_DIRECTIONS, "names a physical side; use the logical one (ms-, start-, …)"),
        (_THEMES, "bypasses the themes; use a token, it changes with the theme"),
    ]
    if rel_path != TOKENS:
        rules.append((_COLOURS, "is a colour of its own; use a token"))
    code = _without_comments(text)
    problems = []
    for patterns, message in rules:
        for pattern in patterns:
            for match in pattern.finditer(code):
                line = code.count("\n", 0, match.start()) + 1
                problems.append(Problem(rel_path, line, f"'{match.group()}' {message}"))
    return sorted(problems, key=lambda problem: problem.line)


def _is_checked(rel_path: str) -> bool:
    name = rel_path.rsplit("/", 1)[-1]
    if Path(name).suffix not in SUFFIXES or ".test." in name:
        return False
    in_copies = rel_path.startswith(COPIES + "/")
    return not in_copies or rel_path.count("/") == COPIES.count("/") + 1


def find_problems(root: Path) -> list[Problem]:
    """Problems of the core and of every module, by file and line."""
    folders = [root / APP, *sorted((root / MODULES).glob("*/mini_app"))]
    problems = []
    for folder in folders:
        for path in sorted(folder.rglob("*")):
            rel_path = path.relative_to(root).as_posix()
            if path.is_file() and _is_checked(rel_path):
                problems += check_file(rel_path, path.read_text(encoding="utf-8"))
    return problems


def main() -> int:
    problems = find_problems(Path.cwd())
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
