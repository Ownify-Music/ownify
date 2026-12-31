"""Extension modules kept in their own folders, one folder per module.

A module folder ``<root>/<name>/`` holds a part for every service it
extends; this service's part is the package ``<root>/<name>/<part>/``.
:class:`ModuleFolderFinder` makes that package importable as
``app.extensions.<name>``, so a module's code imports itself and the core
by their usual names wherever its folder lies. ``<root>`` is
``OWNIFY_EXTENSIONS_DIR`` (``/app/extensions`` in the images, where the
build copies only this service's parts).
"""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType

DEFAULT_ROOT = "/app/extensions"


def extensions_root() -> Path:
    """The folder that holds the module folders."""
    return Path(os.environ.get("OWNIFY_EXTENSIONS_DIR", DEFAULT_ROOT))


def module_names(root: Path, part: str) -> list[str]:
    """Names of the module folders under ``root`` with a ``part`` package."""
    if not root.is_dir():
        return []
    return sorted(
        child.name
        for child in root.iterdir()
        if child.is_dir() and (child / part / "__init__.py").is_file()
    )


class ModuleFolderFinder(importlib.abc.MetaPathFinder):
    """Imports ``<package>.<name>`` from ``<root>/<name>/<part>/``."""

    def __init__(self, package: str, root: Path, part: str) -> None:
        self.package = package
        self.root = root
        self.part = part

    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None = None,
        target: ModuleType | None = None,
    ) -> importlib.machinery.ModuleSpec | None:
        prefix = self.package + "."
        if not fullname.startswith(prefix):
            return None
        name = fullname[len(prefix) :]
        if "." in name:
            return None  # submodules resolve through the package's own path
        init = self.root / name / self.part / "__init__.py"
        if not init.is_file():
            return None
        return importlib.util.spec_from_file_location(
            fullname, init, submodule_search_locations=[str(init.parent)]
        )


def install_finder(package: str, root: Path, part: str) -> ModuleFolderFinder:
    """Put a finder for ``package`` first on ``sys.meta_path`` (once)."""
    for finder in sys.meta_path:
        if isinstance(finder, ModuleFolderFinder) and finder.package == package:
            finder.root, finder.part = root, part
            return finder
    finder = ModuleFolderFinder(package, root, part)
    sys.meta_path.insert(0, finder)
    return finder


ENABLED_VARIABLE = "ENABLED_EXTENSIONS"


def enabled_names(environ: Mapping[str, str] | None = None) -> set[str]:
    """The extensions ``ENABLED_EXTENSIONS`` names (comma-separated; empty = none)."""
    raw = (os.environ if environ is None else environ).get(ENABLED_VARIABLE, "")
    return {name.strip() for name in raw.split(",") if name.strip()}


def url_variable(name: str) -> str:
    """The variable with the address of an extension's container."""
    return f"EXTENSION_{name.upper()}_URL"


def token_variable(name: str) -> str:
    """The variable with the token of an extension's container."""
    return f"EXTENSION_{name.upper()}_TOKEN"


def is_container(name: str) -> bool:
    """Whether the extension is a container that describes itself."""
    return bool(os.environ.get(url_variable(name), "").strip())
