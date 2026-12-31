"""The commands of the wizard, step by step."""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from installer import (
    collection,
    language_model,
    modules,
    navidrome,
    public_address,
    server,
    telegram,
)
from installer.compose import OLDEST, ComposeError
from installer.modules import Modules
from installer.project import Project
from installer.setup import Setup
from installer.texts import t

# the container of each profile that is not started any more
_OF_PROFILE = {"ngrok": "ngrok", "caddy": "caddy", "files": "filebrowser"}
OK, FAILED, REFUSED = 0, 1, 2


class _Before(NamedTuple):
    """What ran before the questions."""

    first_time: bool
    profiles: Sequence[str]
    parts: Sequence[str]


def _before(project: Project, parts: Modules) -> _Before:
    if project.is_new:
        return _Before(True, (), ())
    return _Before(False, project.profiles(), parts.on())


def ready(setup: Setup) -> bool:
    """Whether docker is there and new enough; says what is missing."""
    terminal, compose = setup.terminal, setup.compose
    if not compose.installed():
        terminal.warn(t("Docker is missing: https://docs.docker.com/engine/install/"))
        return False
    version = compose.version()
    if version is None or version < OLDEST:
        needed = ".".join(map(str, OLDEST))
        terminal.warn(
            t("Docker Compose {needed} or newer is needed.", needed=needed)
            + " https://docs.docker.com/compose/install/"
        )
        return False
    if not compose.docker_answers():
        terminal.warn(
            t(
                "Docker does not answer. Is it running, and may you use it? "
                "On Linux: sudo usermod -aG docker $USER, then sign in again."
            )
        )
        return False
    return True


def init(setup: Setup) -> int:
    """Ask for everything, write it down, start, and set up the rest."""
    terminal, project = setup.terminal, setup.project
    if not ready(setup):
        return FAILED
    terminal.say(
        t("Enter takes the answer in brackets. Nothing is written before you agree.")
    )
    parts = Modules(project)
    before = _before(project, parts)
    telegram.ask(setup)
    public_address.ask(setup)
    language_model.ask(setup)
    navidrome.ask(setup)
    server.ask(setup)
    modules.ask(setup, parts)
    if not write(setup):
        return REFUSED
    if not terminal.yes(t("Start Ownify now?")):
        terminal.say(t("Later: ./ownify init again, or docker compose up -d --wait"))
        return OK
    if not start(setup, parts, before):
        return FAILED
    navidrome.after_start(setup)
    modules.after_start(setup, parts, parts.on())
    collection.ask(setup)
    _goodbye(setup)
    return OK


def write(setup: Setup) -> bool:
    """Show what changes and write it; whether that is done."""
    terminal, project = setup.terminal, setup.project
    changes = project.changes()
    terminal.heading(t("Writing"))
    if not changes:
        terminal.good(t("Nothing changes."))
        return True
    for place, names in changes.items():
        new = not project.file(place).exists
        what = t("a new file") if new else ", ".join(names)
        terminal.say(f"  {place}: {what}")
    if not terminal.yes(t("Write this?")):
        terminal.say(t("Nothing was written."))
        return False
    project.write()
    terminal.good(t("Written."))
    return True


def start(setup: Setup, parts: Modules, before: _Before) -> bool:
    """Start what was chosen; whether everything runs.

    Later on only what is missing is fetched: an update is something else.
    """
    terminal, compose = setup.terminal, setup.compose
    terminal.heading(t("Starting"))
    if before.first_time:
        terminal.say(t("The first time this takes several minutes."))
    try:
        for profile in set(before.profiles) - set(setup.project.profiles()):
            if profile in _OF_PROFILE:
                name = _OF_PROFILE[profile]
                compose.do("--profile", profile, "rm", "--stop", "--force", name)
        if before.first_time:
            _get_images(setup, parts)
        elif parts.builds(set(parts.on()) - set(before.parts)):
            # images that lack the new module may lie here already
            compose.do("build")
        compose.do("up", "-d", "--wait", "--remove-orphans")
    except ComposeError as error:
        terminal.warn(t("This did not work: {error}", error=error))
        terminal.say(
            t("docker compose ps shows what is down, docker compose logs why.")
        )
        return False
    terminal.good(t("Ownify runs."))
    return True


def _get_images(setup: Setup, parts: Modules) -> None:
    compose = setup.compose
    if not parts.builds(parts.on()):
        try:
            compose.do("pull")
            return
        except ComposeError:
            question = t("The images cannot be fetched. Build them here instead?")
            if not setup.terminal.yes(question):
                raise
    compose.do("pull", "--ignore-buildable")
    compose.do("build")


def _goodbye(setup: Setup) -> None:
    terminal = setup.terminal
    terminal.heading(t("Left to do"))
    notes = [
        *setup.left_to_do,
        t("/doctor in the bot tells what works and what is not set up."),
    ]
    for number, note in enumerate(notes, 1):
        terminal.say(f"  {number}. {note}")


# ─── ./ownify modules ─────────────────────────────────────────────────────────


def switch_modules(setup: Setup, action: str | None, names: Sequence[str]) -> int:
    """List the optional parts, or switch some of them."""
    terminal, project = setup.terminal, setup.project
    parts = Modules(project)
    if action is None:
        _list_modules(setup, parts)
        return OK
    unknown = [name for name in names if name not in parts.names]
    if unknown or not names:
        known = ", ".join(parts.names)
        terminal.warn(t("Name one or more of: {known}", known=known))
        return REFUSED
    if not _installed(setup, project):
        return REFUSED
    return _switch(setup, parts, names, on=action == "on")


def _list_modules(setup: Setup, parts: Modules) -> None:
    terminal, on = setup.terminal, parts.on()
    for name in parts.names:
        mark = "x" if name in on else " "
        terminal.say(f"[{mark}] {name:<12} {parts.describe(name)}")
    terminal.say(t("Switch: ./ownify modules on NAME, ./ownify modules off NAME"))


def _switch(setup: Setup, parts: Modules, names: Sequence[str], *, on: bool) -> int:
    if not ready(setup):
        return FAILED
    before = _before(setup.project, parts)
    for name in names:
        parts.switch(name, on)
    if on:
        modules.questions(setup, parts, names)
    if not write(setup):
        return REFUSED
    if not start(setup, parts, before):
        return FAILED
    if on:
        modules.after_start(setup, parts, names)
        _goodbye(setup)
    return OK


def import_folder(setup: Setup, folder: str | None, options: Sequence[str]) -> int:
    """``./ownify import``."""
    if not _installed(setup, setup.project):
        return REFUSED
    if not ready(setup):
        return FAILED
    try:
        return collection.bring(setup, folder, options)
    except ComposeError as error:
        setup.terminal.warn(t("This did not work: {error}", error=error))
        return FAILED


def _installed(setup: Setup, project: Project) -> bool:
    if project.is_new:
        setup.terminal.warn(t("Ownify is not set up yet: ./ownify init"))
        return False
    return True
