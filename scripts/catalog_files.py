"""The Fluent catalogs on disk: who owns them and the texts they hold."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from fluent.syntax import FluentParser, ast

SOURCE = "en"
BOT, MINI_APP, COMMON = "bot.ftl", "mini_app.ftl", "common.ftl"
FILES = (COMMON, BOT, MINI_APP)

# the backend's codes, written by ``python -m app.contracts``
PROBLEMS = "contracts/problems.json"

# where each client's code lies, below the repository and below a module
CORE_CODE = {BOT: "tg_bot/app", MINI_APP: "mini_app/src"}
MODULE_CODE = {BOT: "tg_bot", MINI_APP: "mini_app"}

_ID = re.compile(r"[a-z][a-z0-9_]*(-[a-z0-9_]+)*")


@dataclass(frozen=True)
class Problem:
    path: str
    message: str
    warning: bool = False

    def __str__(self) -> str:
        kind = "warning: " if self.warning else ""
        return f"{self.path}: {kind}{self.message}"


@dataclass
class Text:
    """One message of one language."""

    id: str
    path: str
    file: str
    pattern: ast.Pattern


@dataclass
class Owner:
    """The core or one module: its catalogs and its code."""

    name: str
    folder: Path
    code: dict[str, Path]
    texts: dict[str, dict[str, Text]] = field(default_factory=dict)

    @property
    def is_module(self) -> bool:
        return bool(self.name)


def read_catalog(path: Path, label: str) -> tuple[list[Text], list[Problem]]:
    source = path.read_text(encoding="utf-8")
    texts, problems = [], []
    for entry in FluentParser().parse(source).body:
        if isinstance(entry, ast.Junk):
            line = source.count("\n", 0, entry.span.start) + 1
            reason = entry.annotations[0].message if entry.annotations else "syntax"
            problems.append(Problem(f"{label}:{line}", f"cannot be read: {reason}"))
        elif isinstance(entry, ast.Message | ast.Term):
            name = entry.id.name
            if isinstance(entry, ast.Term) or entry.attributes or entry.value is None:
                problems.append(
                    Problem(label, f"{name}: only plain messages, no terms, attributes")
                )
                continue
            if not _ID.fullmatch(name):
                problems.append(Problem(label, f"{name}: lower-case words and '-'"))
            texts.append(Text(name, label, path.name, entry.value))
    return texts, problems


def read_owner(owner: Owner, root: Path) -> list[Problem]:
    problems: list[Problem] = []
    if not owner.folder.is_dir():
        return problems
    for folder in sorted(p for p in owner.folder.iterdir() if p.is_dir()):
        known = owner.texts.setdefault(folder.name, {})
        for name in FILES:
            path = folder / name
            if not path.is_file():
                continue
            texts, found = read_catalog(path, label_of(path, root))
            problems += found
            for text in texts:
                if text.id in known:
                    problems.append(Problem(text.path, f"{text.id}: written twice"))
                known[text.id] = text
    return problems


def label_of(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def find_owners(root: Path, extensions: Path) -> list[Owner]:
    """The core first, then every module folder with catalogs."""
    owners = [
        Owner(
            "",
            root / "locales",
            {client: root / path for client, path in CORE_CODE.items()},
        )
    ]
    if extensions.is_dir():
        owners += [
            Owner(
                folder.name,
                folder / "locales",
                {client: folder / path for client, path in MODULE_CODE.items()},
            )
            for folder in sorted(extensions.iterdir())
            if (folder / "locales").is_dir()
        ]
    return owners


def problem_codes(owner: Owner, root: Path) -> dict[str, list[str]]:
    """Text id → params of every problem code of ``owner``."""
    folder = owner.folder.parent if owner.is_module else root
    path = folder / PROBLEMS
    if not path.is_file():
        return {}
    prefix = f"{owner.name}-problem-" if owner.is_module else "problem-"
    codes = json.loads(path.read_text(encoding="utf-8"))["codes"]
    return {f"{prefix}{code}": params for code, params in codes.items()}
