"""Music that lies somewhere else on this computer."""

from __future__ import annotations

import os
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

from installer.compose import ComposeError
from installer.setup import Setup
from installer.texts import t

COMPOSE_FILE = "compose.collection.yml"
_INSIDE = "/collection"
_AUDIO = frozenset(
    {
        *(".flac", ".mp3", ".m4a", ".mp4", ".ogg", ".oga"),
        *(".opus", ".wav", ".aif", ".aiff", ".wv", ".ape"),
    }
)
# the exit codes of the import: all of it is in the library, or nearly
_DONE = (0, 3)


def size_of(folder: Path) -> tuple[int, int]:
    """How many audio files there are, and their bytes."""
    files = size = 0
    for place, folders, names in os.walk(folder):
        folders[:] = [name for name in folders if not name.startswith(".")]
        for name in names:
            if Path(name).suffix.lower() not in _AUDIO:
                continue
            try:
                size += (Path(place) / name).stat().st_size
            except OSError:
                # a link that leads nowhere, or a file that is gone by now
                continue
            files += 1
    return files, size


def ask(setup: Setup) -> None:
    """Offer to import a collection, once everything runs."""
    terminal = setup.terminal
    terminal.heading(t("Your music"))
    terminal.say(t("Sorted albums can be copied into data/music, one folder each."))
    if not terminal.yes(
        t("Is there music on this computer that Ownify shall import now?"), False
    ):
        return
    try:
        bring(setup, None, ())
    except ComposeError as error:
        terminal.warn(t("This did not work: {error}", error=error))
        terminal.warn(t("Try it again with ./ownify import"))


def _path(answer: str) -> Path:
    """A folder as it was typed: relative to where the wizard was called."""
    return Path(os.environ.get("OWNIFY_FROM", ""), Path(answer).expanduser())


def _problem(setup: Setup, answer: str) -> str | None:
    folder = _path(answer)
    if not folder.is_dir():
        return t("There is no such folder.")
    real = folder.resolve()
    library = (setup.project.folder / "data" / "music").resolve()
    if real == library or real in library.parents or library in real.parents:
        return t("This is the library itself: /scan in the bot registers new albums.")
    return None


def bring(setup: Setup, folder: str | None, options: Sequence[str]) -> int:
    """Show the backend the folder, import from it, and take it away again."""
    terminal, project = setup.terminal, setup.project
    if folder is None:
        folder = terminal.ask(
            t("Folder with the music"),
            project.root.get("COLLECTION_DIR"),
            check=lambda answer: _problem(setup, answer),
            required=True,
        )
    elif problem := _problem(setup, folder):
        terminal.warn(problem)
        return 2
    path = _path(folder).resolve()
    if not _room_for(setup, path):
        return 2
    project.root.set("COLLECTION_DIR", path.as_posix())
    project.use_compose_file(COMPOSE_FILE, True)
    project.write()
    code = 1
    try:
        setup.compose.do("up", "-d", "--wait", "backend")
        code = setup.compose.attached(
            "exec",
            *(() if sys.stdin.isatty() else ("-T",)),
            *("backend", "python", "-m", "app.cli", "import", _INSIDE),
            *options,
        )
    finally:
        project.use_compose_file(COMPOSE_FILE, False)
        project.write()
    if code not in _DONE:
        terminal.warn(t("Try it again with ./ownify import"))
    # the originals are not needed any more: they were copied
    setup.compose.do("up", "-d", "--wait", "backend")
    return code


def _room_for(setup: Setup, folder: Path) -> bool:
    terminal = setup.terminal
    files, size = size_of(folder)
    if not files:
        terminal.warn(t("There is no audio file in it."))
        return False
    gb = 1024**3
    free = shutil.disk_usage(setup.project.folder).free
    terminal.say(
        t(
            "{files} audio files, {size} GB. They are copied, the originals stay "
            "as they are; {free} GB are free.",
            files=files,
            size=round(size / gb, 1),
            free=round(free / gb, 1),
        )
    )
    if size < free:
        return True
    terminal.warn(t("The disk of Ownify is too small for a copy."))
    return False
