"""Checks of the public documents: links, settings coverage, paired translations.

Run from the repository root (standard library only)::

    python scripts/check_docs.py

Prints one line per problem (``file:line: message``) and exits with ``1``
when there is any. Checks:

* **links** — every relative link of a public document (``README``,
  ``SETUP``, ``EXTENSIONS`` and ``CHANGELOG``, each in English and Russian)
  points at an existing file that git tracks, and every ``#anchor`` at an
  existing heading. Anchor rule: the heading text in lower case, spaces
  become ``-``, every other character that is not a letter, a digit or ``-``
  is removed (so ``_``, ``.``, ``/`` and backticks disappear) and runs of
  ``-`` collapse into one;
* **settings** — every variable a service's ``config.py`` (or a module's
  ``backend/settings.py`` or ``tg_bot/settings.py``) reads is listed in that
  service's ``.env.example``, in the module's (``tg_bot/.env.example`` for its
  bot part), in the root ``.env.example`` or in a module's ``compose.env.example`` (the
  lines a module adds to the root ``.env``);
* **pairs** — each English document and its Russian translation have the
  same heading levels in the same order and the same number of code blocks.

Files git does not track are skipped; outside a git checkout every file
counts.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

PAIRS = (
    ("README.md", "README.ru.md"),
    ("SETUP.md", "SETUP.ru.md"),
    ("EXTENSIONS.md", "EXTENSIONS.ru.md"),
    ("CHANGELOG.md", "CHANGELOG.ru.md"),
)
PUBLIC_DOCUMENTS = tuple(name for pair in PAIRS for name in pair)
CORE_SERVICES = (
    ("backend/app/config.py", "backend/.env.example"),
    ("tg_bot/app/config.py", "tg_bot/.env.example"),
)
ROOT_ENV_EXAMPLE = ".env.example"

_LINK = re.compile(r"\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")
_ALIAS = re.compile(r"""(?:validation_)?alias\s*=\s*["']([A-Z][A-Z0-9_]*)["']""")
_ENV_LINE = re.compile(r"^\s*#?\s*([A-Z][A-Z0-9_]*)\s*=")
_NOT_ANCHOR_CHAR = re.compile(r"[^\w\- ]|_")
_HYPHENS = re.compile(r"-{2,}")


@dataclass(frozen=True)
class Problem:
    """One documentation problem."""

    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


# ─── Repository helpers ───────────────────────────────────────────────────────


def tracked_files(root: Path) -> frozenset[str] | None:
    """Paths git tracks under ``root`` (POSIX, relative); ``None`` without git."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return frozenset(p for p in result.stdout.decode("utf-8").split("\0") if p)


def services(root: Path) -> list[tuple[str, str]]:
    """``(settings file, its .env.example)`` of every service and module part."""
    found = list(CORE_SERVICES)
    for settings in sorted(root.glob("extensions/*/backend/settings.py")):
        module = settings.parent.parent
        found.append(_pair(root, settings, module / ".env.example"))
    for settings in sorted(root.glob("extensions/*/tg_bot/settings.py")):
        found.append(_pair(root, settings, settings.parent / ".env.example"))
    for config in sorted(root.glob("extensions/*/services/*/app/config.py")):
        service = config.parent.parent
        found.append(_pair(root, config, service / ".env.example"))
    return found


def _pair(root: Path, settings: Path, example: Path) -> tuple[str, str]:
    return (
        settings.relative_to(root).as_posix(),
        example.relative_to(root).as_posix(),
    )


def root_env_names(root: Path) -> set[str]:
    """Names of the root ``.env`` example and the modules' lines for it."""
    names = env_example_names(_read(root, ROOT_ENV_EXAMPLE))
    for example in sorted(root.glob("extensions/*/compose.env.example")):
        names |= env_example_names(example.read_text(encoding="utf-8"))
    return names


def _read(root: Path, rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")


# ─── Markdown helpers ─────────────────────────────────────────────────────────


def anchor_of(heading: str) -> str:
    """The anchor of a heading under the repository's rule."""
    slug = _NOT_ANCHOR_CHAR.sub("", heading.strip().lower()).replace(" ", "-")
    return _HYPHENS.sub("-", slug)


def outside_code(text: str) -> Iterator[tuple[int, str]]:
    """``(line number, line)`` of every line outside fenced code blocks."""
    in_code = False
    for number, line in enumerate(text.splitlines(), start=1):
        if _FENCE.match(line):
            in_code = not in_code
            continue
        if not in_code:
            yield number, line


def headings(text: str) -> list[tuple[int, int, str]]:
    """``(line number, level, text)`` of every heading outside code."""
    found = []
    for number, line in outside_code(text):
        match = _HEADING.match(line)
        if match:
            found.append((number, len(match.group(1)), match.group(2)))
    return found


def code_block_count(text: str) -> int:
    """Number of fenced code blocks."""
    return sum(1 for line in text.splitlines() if _FENCE.match(line)) // 2


def public_documents(root: Path, tracked: frozenset[str] | None) -> list[Path]:
    """The public documents present (and tracked, when git knows)."""
    return [
        root / name
        for name in PUBLIC_DOCUMENTS
        if (root / name).is_file() and (tracked is None or name in tracked)
    ]


# ─── Links ────────────────────────────────────────────────────────────────────


def check_links(
    root: Path, files: Iterable[Path], tracked: frozenset[str] | None = None
) -> list[Problem]:
    """Missing (or untracked) link targets and missing anchors."""
    anchors: dict[Path, set[str]] = {}
    problems = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        for number, line in outside_code(text):
            for match in _LINK.finditer(line):
                problem = _check_target(root, path, match.group(1), anchors, tracked)
                if problem:
                    problems.append(Problem(rel, number, problem))
    return problems


def _check_target(
    root: Path,
    source: Path,
    target: str,
    anchors: dict[Path, set[str]],
    tracked: frozenset[str] | None,
) -> str | None:
    if target.startswith(("http://", "https://", "mailto:", "tel:")):
        return None
    file_part, _, anchor = target.partition("#")
    base = root if file_part.startswith("/") else source.parent
    dest = (base / file_part.lstrip("/")).resolve() if file_part else source
    if not dest.exists():
        return f"link to a missing file: {target}"
    if tracked is not None and dest.is_file() and not _is_tracked(root, dest, tracked):
        return f"link to a file git does not track: {target}"
    if not anchor or dest.suffix != ".md":
        return None
    if dest not in anchors:
        text = dest.read_text(encoding="utf-8")
        anchors[dest] = {anchor_of(h) for _, _, h in headings(text)}
    if anchor.lower() not in anchors[dest]:
        return f"link to a missing heading: {target}"
    return None


def _is_tracked(root: Path, dest: Path, tracked: frozenset[str]) -> bool:
    try:
        rel = dest.relative_to(root.resolve()).as_posix()
    except ValueError:
        return False
    return rel in tracked


# ─── Settings ─────────────────────────────────────────────────────────────────


def settings_read(config_text: str) -> set[str]:
    """Environment variables a ``config.py`` declares (``alias=``)."""
    return set(_ALIAS.findall(config_text))


def env_example_names(text: str) -> set[str]:
    """Variables an ``.env.example`` lists (commented-out ones included)."""
    return {m.group(1) for line in text.splitlines() if (m := _ENV_LINE.match(line))}


def check_settings(root: Path) -> list[Problem]:
    """Settings a service reads that its examples do not list."""
    problems = []
    shared = root_env_names(root)
    for config, example in services(root):
        if not (root / config).is_file():
            continue
        names = settings_read(_read(root, config))
        listed = shared
        if (root / example).is_file():
            listed = listed | env_example_names(_read(root, example))
        for name in sorted(names - listed):
            problems.append(
                Problem(example, 1, f"{name} (read in {config}) is not listed")
            )
    return problems


# ─── Paired translations ──────────────────────────────────────────────────────


def check_pairs(
    root: Path,
    pairs: Iterable[tuple[str, str]] = PAIRS,
    tracked: frozenset[str] | None = None,
) -> list[Problem]:
    """Translations whose heading structure or code blocks differ.

    A pair whose English document is absent (or untracked) is skipped; a
    present English document without its translation is a problem.
    """
    problems = []
    for original, translation in pairs:
        if not _present(root, original, tracked):
            continue
        if not _present(root, translation, tracked):
            problems.append(Problem(original, 1, f"{translation} is missing"))
            continue
        problems += _compare(original, translation, root)
    return problems


def _present(root: Path, rel: str, tracked: frozenset[str] | None) -> bool:
    return (root / rel).is_file() and (tracked is None or rel in tracked)


def _compare(original: str, translation: str, root: Path) -> list[Problem]:
    problems = []
    a, b = _read(root, original), _read(root, translation)
    levels_a = [(level, n) for n, level, _ in headings(a)]
    levels_b = [(level, n) for n, level, _ in headings(b)]
    for (level_a, line_a), (level_b, line_b) in zip(levels_a, levels_b, strict=False):
        if level_a != level_b:
            problems.append(
                Problem(
                    translation,
                    line_b,
                    f"heading level {level_b} differs from level {level_a} "
                    f"at {original}:{line_a}",
                )
            )
            break
    if len(levels_a) != len(levels_b):
        problems.append(
            Problem(
                translation,
                1,
                f"{len(levels_b)} headings, {original} has {len(levels_a)}",
            )
        )
    if code_block_count(a) != code_block_count(b):
        problems.append(
            Problem(
                translation,
                1,
                f"{code_block_count(b)} code blocks, {original} has "
                f"{code_block_count(a)}",
            )
        )
    return problems


# ─── Entry point ──────────────────────────────────────────────────────────────


def run(root: Path) -> list[Problem]:
    """Every problem of the public documents under ``root``."""
    tracked = tracked_files(root)
    return (
        check_links(root, public_documents(root, tracked), tracked)
        + check_settings(root)
        + check_pairs(root, PAIRS, tracked)
    )


def main() -> int:
    """Print the problems; ``1`` when there is any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    problems = run(root.resolve())
    for problem in problems:
        print(problem)
    print(f"documentation checks: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
