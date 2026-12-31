"""Optional parts: the modules of ``extensions/`` and the file manager.

A module that wants to be offered has ``installer.py`` in its folder with
``MODULE = Module(...)``. It imports only this package and the standard
library.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from installer.project import Project
from installer.setup import Setup
from installer.terminal import Choice
from installer.texts import add_russian, t

FILES = "files"


@dataclass(frozen=True)
class Module:
    """An optional part, as the wizard offers it.

    Attributes:
        title: Its name.
        about: What it is for, in a few words.
        needs: Memory, disk, accounts.
        compose: Whether it has a ``compose.yml``.
        secrets: Variables of the root ``.env`` that get a random value.
        builds: The released images lack it: images are built from the source.
        ask: Its own questions.
        after_start: What it does when the containers run.
        russian: The Russian for its texts.
    """

    title: str
    about: str
    needs: str
    compose: bool = True
    secrets: Sequence[str] = ()
    builds: bool = False
    ask: Callable[[Setup], None] | None = None
    after_start: Callable[[Setup], None] | None = None
    russian: Mapping[str, str] = field(default_factory=dict)


_FILE_MANAGER = Module(
    title="File manager",
    about="puts music into the import folder from the browser",
    needs="512 MB of memory",
)


def find_modules(folder: Path) -> dict[str, Module]:
    """The modules of ``extensions/`` the wizard can offer, by name."""
    found = {}
    for path in sorted((folder / "extensions").glob("*/installer.py")):
        name = path.parent.name
        module = _load(name, path)
        add_russian(module.russian)
        found[name] = module
    return found


def _load(name: str, path: Path) -> Module:
    spec = importlib.util.spec_from_file_location(f"ownify_installer_{name}", path)
    assert spec is not None and spec.loader is not None
    code = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = code
    spec.loader.exec_module(code)
    module = code.MODULE
    assert isinstance(module, Module)
    return module


class Modules:
    """What is on, and switching it."""

    def __init__(self, project: Project) -> None:
        self._project = project
        self.found = find_modules(project.folder)

    @property
    def names(self) -> list[str]:
        return [*self.found, FILES]

    def on(self) -> list[str]:
        enabled = self._project.modules()
        names = [name for name in self.found if name in enabled]
        return [*names, FILES] if FILES in self._project.profiles() else names

    def describe(self, name: str) -> str:
        module = self.found.get(name, _FILE_MANAGER)
        about, needs = t(module.about), t(module.needs)
        return f"{t(module.title)}: {about} ({needs})"

    def switch(self, name: str, on: bool) -> None:
        if name == FILES:
            self._project.use_profile(FILES, on)
            return
        module = self.found[name]
        self._project.use_module(name, on)
        if module.compose:
            self._project.use_compose_file(f"extensions/{name}/compose.yml", on)
        if on:
            for secret in module.secrets:
                self._project.generate(self._project.root, secret)

    def builds(self, names: Iterable[str]) -> bool:
        """Whether one of them is missing in the released images."""
        return any(self.found[n].builds for n in names if n in self.found)


def ask(setup: Setup, modules: Modules) -> None:
    """Which optional parts run, and their own questions."""
    terminal = setup.terminal
    terminal.heading(t("Optional parts"))
    chosen = terminal.choose_some(
        t("What else shall run? All of it can be switched later."),
        [Choice(name, modules.describe(name)) for name in modules.names],
        modules.on(),
    )
    for name in modules.names:
        modules.switch(name, name in chosen)
    questions(setup, modules, chosen)


def questions(setup: Setup, modules: Modules, names: Sequence[str]) -> None:
    for name in names:
        module = modules.found.get(name)
        if module is not None and module.ask is not None:
            module.ask(setup)


def after_start(setup: Setup, modules: Modules, names: Sequence[str]) -> None:
    for name in names:
        module = modules.found.get(name)
        if module is not None and module.after_start is not None:
            module.after_start(setup)
