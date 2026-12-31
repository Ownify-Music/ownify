"""Use of the texts: ids the code asks for, and ids nothing uses."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from catalog_files import COMMON, SOURCE, Owner, Problem, label_of, problem_codes
from catalog_patterns import references

CODE_SUFFIXES = {".py", ".ts", ".tsx"}
# copies the build makes inside mini_app/src
_COPIES = re.compile(r"mini_app/src/(locales|extensions/[^/]+)/")
_CALL = re.compile(
    r"""(?<![\w.])(?:t|plain)(?:\.rich)?\(\s*(?:"([\w-]+)"|'([\w-]+)')"""
)
_LITERAL = re.compile(r"""["'`]([a-z][a-z0-9_]*(?:-[a-z0-9_]+)*)["'`]""")
_PREFIX = re.compile(r"""["'`]([a-z][a-z0-9_]*(?:-[a-z0-9_]+)*-)\$?\{""")


def code_files(folder: Path, root: Path) -> Iterator[tuple[str, str]]:
    """``(label, text)`` of the code below ``folder``, tests and copies left out."""
    if not folder.is_dir():
        return
    for path in sorted(folder.rglob("*")):
        label = label_of(path, root)
        if (
            path.suffix in CODE_SUFFIXES
            and ".test." not in path.name
            and not _COPIES.search(label)
            and path.is_file()
        ):
            yield label, path.read_text(encoding="utf-8")


def _asked_by_data(owner: Owner, root: Path) -> set[str]:
    """Ids no code of a client names: other texts or the backend do."""
    texts = owner.texts.get(SOURCE, {})
    named = {name for text in texts.values() for name in references(text.pattern)}
    # rows of the configuration check: the backend sends their names
    checks = {
        text_id
        for text_id in texts
        if owner.is_module and text_id.startswith(f"{owner.name}-check-")
    }
    return named | checks | set(problem_codes(owner, root))


def _known_to(client: str, core: Owner, owner: Owner) -> set[str]:
    """Ids of the core and of ``owner`` that a client can show."""
    return {
        text.id
        for source in (core, owner)
        for text in source.texts.get(SOURCE, {}).values()
        if text.file in (COMMON, client)
    }


def usage_problems(owners: list[Owner], root: Path) -> list[Problem]:
    """Ids the code asks for that do not exist, and ids nothing uses."""
    core = owners[0]
    problems: list[Problem] = []
    used: set[str] = set()
    prefixes: set[str] = set()
    for owner in owners:
        used |= _asked_by_data(owner, root)
        for client, folder in owner.code.items():
            known = _known_to(client, core, owner)
            for label, code in code_files(folder, root):
                used |= set(_LITERAL.findall(code))
                prefixes |= set(_PREFIX.findall(code))
                asked = {a or b for a, b in _CALL.findall(code)}
                problems += [
                    Problem(label, f"asks for the text {name}, which {client} lacks")
                    for name in sorted(asked - known)
                ]
    used |= {f"{name}-emoji" for name in used}
    problems += [
        Problem(text.path, f"{text.id}: nothing uses this text")
        for owner in owners
        for text in owner.texts.get(SOURCE, {}).values()
        if text.id not in used and not text.id.startswith(tuple(prefixes))
    ]
    return problems
