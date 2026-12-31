"""Mini App boundaries: features and extensions never import each other.

Every folder under ``mini_app/src/features/`` owns its pages, hooks and
components; every module folder ``extensions/<name>/`` has a Mini App part
(``mini_app/``, copied to ``mini_app/src/extensions/<name>/`` by the build)
that adds routes, navigation, home tiles and slot components. What several
of them need lives outside both (``api/``, ``hooks/``, ``components/``,
``providers/``) or comes from the backend. A feature may read the collected
contributions through ``src/extensions/index.ts`` and ``types.ts`` but never
imports an extension folder; an extension imports neither a feature nor
another extension, and of the app itself only what is made for it: ``ui``
(components, texts, formats), ``api/``, ``hooks/``, ``i18n/`` and
``extensions/types``. The SDK of Telegram is imported by ``surroundings/``
alone, because the app also runs without Telegram. The script lists every import of a ``.ts`` / ``.tsx``
file that breaks a rule, one ``file:line: message`` per problem, and exits
with ``1`` when there is one. Standard library only, run from the
repository root: ``python scripts/check_feature_imports.py``.
"""

from __future__ import annotations

import posixpath
import re
import sys
from pathlib import Path
from typing import NamedTuple

APP = "mini_app/src"
FEATURES = "mini_app/src/features"
EXTENSIONS = "mini_app/src/extensions"
# module folders; their Mini App parts are copied under EXTENSIONS by the build
MODULES = "extensions"
# the only folder that knows Telegram's SDK, and the names of its packages
SURROUNDINGS = "mini_app/src/surroundings/"
TELEGRAM_SDK = ("@tma.js/", "@telegram-apps/")
_SPECIFIERS = re.compile(
    r"""(?:\bfrom\s*|\bimport\s*\(\s*|^\s*import\s+)['"]([^'"]+)['"]""",
    re.MULTILINE,
)


class Problem(NamedTuple):
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


def _folder_under(base: str, rel_path: str) -> str | None:
    """The first folder below ``base`` that ``rel_path`` lies in."""
    prefix = base + "/"
    if not rel_path.startswith(prefix):
        return None
    rest = rel_path[len(prefix) :]
    return rest.split("/", 1)[0] if "/" in rest else None


def feature_of(rel_path: str) -> str | None:
    """The feature a path under ``mini_app/src/features/`` belongs to."""
    return _folder_under(FEATURES, rel_path)


# the loader and its types sit in extensions/ itself and belong to the core
CORE_EXTENSION_FILES = frozenset({"index", "types"})


def extension_of(rel_path: str) -> str | None:
    """The extension a path under ``mini_app/src/extensions/`` belongs to."""
    name = _folder_under(EXTENSIONS, rel_path)
    return None if name in CORE_EXTENSION_FILES else name


# what an extension may import of the app, relative to APP
EXTENSION_API = ("ui", "api", "hooks", "i18n", "extensions/types")


def _is_extension_api(target: str) -> bool:
    return any(
        target == f"{APP}/{entry}" or target.startswith(f"{APP}/{entry}/")
        for entry in EXTENSION_API
    )


def _problem(own_kind: str, own: str, spec: str, kind: str, other: str) -> str:
    return (
        f"{own_kind} '{own}' imports '{spec}' from {kind} '{other}'; "
        "move what both need out of features/ and extensions/ or read it "
        "from the API"
    )


def _crossing(owner: tuple[str, str], target: str, spec: str) -> str | None:
    """The message when ``owner`` (kind, name) may not import ``target``."""
    kind, own = owner
    feature = feature_of(target + "/x")  # "/x": an index import resolves too
    extension = extension_of(target + "/x")
    if feature is not None and (kind == "extension" or feature != own):
        return _problem(kind, own, spec, "feature", feature)
    if extension is not None and (kind == "feature" or extension != own):
        return _problem(kind, own, spec, "extension", extension)
    if kind == "extension" and extension is None and not _is_extension_api(target):
        return (
            f"extension '{own}' imports '{spec}'; an extension uses "
            f"{', '.join(EXTENSION_API)}"
        )
    return None


def _telegram(rel_path: str, spec: str) -> str | None:
    if rel_path.startswith(SURROUNDINGS):
        return None
    return f"imports '{spec}'; only surroundings/ knows the SDK of Telegram"


def check_file(rel_path: str, text: str) -> list[Problem]:
    """Imports of ``rel_path`` that cross a boundary."""
    feature = feature_of(rel_path)
    extension = extension_of(rel_path)
    if feature is not None:
        owner = ("feature", feature)
    elif extension is not None:
        owner = ("extension", extension)
    else:
        owner = None
    problems = []
    folder = posixpath.dirname(rel_path)
    for match in _SPECIFIERS.finditer(text):
        spec = match.group(1)
        if spec.startswith(TELEGRAM_SDK):
            message = _telegram(rel_path, spec)
        elif spec.startswith(".") and owner is not None:
            target = posixpath.normpath(posixpath.join(folder, spec))
            message = _crossing(owner, target, spec)
        else:
            continue
        if message is not None:
            line = text.count("\n", 0, match.start(1)) + 1
            problems.append(Problem(rel_path, line, message))
    return problems


def _sources(root: Path) -> list[tuple[str, Path]]:
    """``(path as the build sees it, file)`` of every checked TypeScript file.

    A module folder's Mini App part ``extensions/<name>/mini_app/`` is checked
    at the place the build copies it to, ``mini_app/src/extensions/<name>/``;
    copies already there are skipped.
    """
    files: list[tuple[str, Path]] = []
    copies = root / EXTENSIONS
    for path in (root / APP).rglob("*"):
        if copies not in path.parents or path.parent == copies:
            files.append((path.relative_to(root).as_posix(), path))
    modules = root / MODULES
    if modules.is_dir():
        for part in sorted(modules.glob("*/mini_app")):
            name = part.parent.name
            for path in part.rglob("*"):
                inner = path.relative_to(part).as_posix()
                files.append((f"{EXTENSIONS}/{name}/{inner}", path))
    return sorted(files)


def check(root: Path) -> list[Problem]:
    """Every boundary-crossing import of the Mini App's features and extensions."""
    problems: list[Problem] = []
    for rel, path in _sources(root):
        if path.suffix in {".ts", ".tsx"} and path.is_file():
            problems.extend(check_file(rel, path.read_text(encoding="utf-8")))
    return problems


def main() -> int:
    problems = check(Path.cwd())
    for problem in problems:
        print(problem)
    print(f"feature and extension imports: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
