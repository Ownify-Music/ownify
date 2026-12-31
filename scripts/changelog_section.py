"""Release notes from the CHANGELOGs: one version's section of both files.

``CHANGELOG.md`` and ``CHANGELOG.ru.md`` follow Keep a Changelog: every
release is a ``## [X.Y.Z] - YYYY-MM-DD`` heading, and link definitions
(``[X.Y.Z]: https://…``) close the file. The script cuts the section of one
version from each file and prints the English text followed by the Russian
one folded into ``<details>``: the body of the GitHub Release that
``.github/workflows/release.yml`` publishes. A missing or undated section,
or a version that is not ``X.Y.Z``, is an error (exit code 1), so a tag
without its CHANGELOG entry stops the release before anything is built.
Standard library only, run from the repository root:
``python scripts/changelog_section.py v0.1.0 > notes.md``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ENGLISH = Path("CHANGELOG.md")
RUSSIAN = Path("CHANGELOG.ru.md")
RUSSIAN_SUMMARY = "Русская версия"

_VERSION = re.compile(r"v?(\d+\.\d+\.\d+)")
_HEADING = re.compile(r"^## \[(?P<name>[^\]]+)\](?P<rest>.*)$")
_DATED = re.compile(r"^ - \d{4}-\d{2}-\d{2}$")
_LINK_DEFINITION = re.compile(r"^\[[^\]]+\]:\s")


class ChangelogError(Exception):
    """The CHANGELOG has no usable section for the version."""


def parse_version(text: str) -> str:
    """``X.Y.Z`` from ``X.Y.Z`` or a tag ``vX.Y.Z``."""
    match = _VERSION.fullmatch(text.strip())
    if match is None:
        raise ChangelogError(f"{text!r} is not a version X.Y.Z")
    return match.group(1)


def section(text: str, version: str, source: str = "CHANGELOG") -> str:
    """The body of ``## [version] - date``, without the heading."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        heading = _HEADING.match(line)
        if heading is None or heading.group("name") != version:
            continue
        if not _DATED.match(heading.group("rest")):
            raise ChangelogError(f"{source}: the heading of {version} has no date")
        start = index + 1
        break
    if start is None:
        raise ChangelogError(f"{source}: no section for {version}")
    body: list[str] = []
    for line in lines[start:]:
        if line.startswith("## ") or _LINK_DEFINITION.match(line):
            break
        body.append(line)
    result = "\n".join(body).strip()
    if not result:
        raise ChangelogError(f"{source}: the section of {version} is empty")
    return result


def release_notes(english: str, russian: str, version: str) -> str:
    """The English section, then the Russian one inside ``<details>``."""
    first = section(english, version, str(ENGLISH))
    second = section(russian, version, str(RUSSIAN))
    return (
        f"{first}\n\n<details>\n<summary>{RUSSIAN_SUMMARY}</summary>\n\n"
        f"{second}\n\n</details>\n"
    )


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: changelog_section.py VERSION", file=sys.stderr)
        return 2
    try:
        version = parse_version(argv[0])
        notes = release_notes(
            ENGLISH.read_text(encoding="utf-8"),
            RUSSIAN.read_text(encoding="utf-8"),
            version,
        )
    except (ChangelogError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(notes.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
