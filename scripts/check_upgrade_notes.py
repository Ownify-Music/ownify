"""A release that changes how Ownify is set up tells what to do about it.

Compares two trees: the release before and this one. Where the templates of
the ``.env`` files, the compose files, the configuration of the gateway,
Caddy and the file manager, or the migrations differ, the version's section
of both CHANGELOGs needs ``### Upgrading`` (``### Обновление``): what to do,
or that nothing is to be done. Comments do not count. Exit code 1 without the
notes. Standard library only, run from the repository root:
``python scripts/check_upgrade_notes.py OLD_TREE v0.2.0``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import changelog_section

HEADINGS = {
    changelog_section.ENGLISH: "### Upgrading",
    changelog_section.RUSSIAN: "### Обновление",
}
_WATCHED = (
    "**/.env.example",
    "**/compose.env.example",
    "docker-compose.yml",
    "compose.*.yml",
    "extensions/*/compose.yml",
    "gateway/*",
    "caddy/*",
    "filebrowser/*",
)
_MIGRATIONS = (
    "backend/alembic/versions/*.py",
    "extensions/*/backend/migrations/*.py",
)


def _matter(path: Path) -> list[str]:
    """The lines that do something."""
    lines = path.read_text(encoding="utf-8").splitlines()
    stripped = (line.strip() for line in lines)
    return [line for line in stripped if line and not line.startswith("#")]


def _found(tree: Path, patterns: tuple[str, ...]) -> dict[str, Path]:
    return {
        path.relative_to(tree).as_posix(): path
        for pattern in patterns
        for path in tree.glob(pattern)
        if path.is_file() and "node_modules" not in path.parts
    }


def changed(old: Path, new: Path) -> list[str]:
    """The files that make an upgrade more than new images."""
    before, now = _found(old, _WATCHED), _found(new, _WATCHED)
    names = {
        name
        for name in before.keys() | now.keys()
        if name not in before
        or name not in now
        or _matter(before[name]) != _matter(now[name])
    }
    # an old migration never changes, a new one is enough
    names |= _found(old, _MIGRATIONS).keys() ^ _found(new, _MIGRATIONS).keys()
    return sorted(names)


def missing_notes(new: Path, version: str) -> list[str]:
    """The CHANGELOGs whose section of ``version`` has no upgrade notes."""
    missing = []
    for name, heading in HEADINGS.items():
        text = (new / name).read_text(encoding="utf-8")
        body = changelog_section.section(text, version, str(name))
        _, found, notes = body.partition(f"{heading}\n")
        if not found or not notes.split("\n### ")[0].strip():
            missing.append(f"{name}: {version} has no {heading!r}")
    return missing


def problems(old: Path, new: Path, version: str) -> list[str]:
    """What stops the release; empty when the notes are there or not needed."""
    names = changed(old, new)
    missing = missing_notes(new, version) if names else []
    return [*missing, *(f"  changed: {name}" for name in names)] if missing else []


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: check_upgrade_notes.py OLD_TREE VERSION", file=sys.stderr)
        return 2
    try:
        version = changelog_section.parse_version(argv[1])
        found = problems(Path(argv[0]), Path(), version)
    except (changelog_section.ChangelogError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for line in found:
        print(line, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    # the console of Windows has no Cyrillic everywhere
    sys.stderr.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    sys.exit(main(sys.argv[1:]))
