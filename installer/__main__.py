"""``./ownify``: init, modules, import."""

from __future__ import annotations

import argparse
import locale
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from installer import steps, texts
from installer.compose import Compose
from installer.project import Project
from installer.setup import Setup
from installer.terminal import Choice, Terminal
from installer.texts import t

_FOLDER = Path(__file__).resolve().parents[1]
INTERRUPTED = 130


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="./ownify", description="Sets up Ownify on this computer."
    )
    parser.add_argument("--language", choices=tuple(texts.LANGUAGES))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="set up Ownify, or change what was answered")
    switch = commands.add_parser("modules", help="list or switch the optional parts")
    switch.add_argument("action", nargs="?", choices=("on", "off"))
    switch.add_argument("names", nargs="*", metavar="NAME")
    bring = commands.add_parser(
        "import",
        help="import music from a folder of this computer",
        epilog="Further options go to the import, e.g. --dry-run or --yes.",
    )
    bring.add_argument("folder", nargs="?")
    return parser


def _system_language() -> str:
    named = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    if not named:
        try:
            named = locale.getlocale()[0] or ""
        except ValueError:
            named = ""
    return "ru" if named.lower().startswith("ru") else "en"


def _choose_language(terminal: Terminal) -> str:
    choices = [Choice(key, name) for key, name in texts.LANGUAGES.items()]
    return terminal.choose("Language / Язык", choices, _system_language())


def main(argv: Sequence[str] | None = None) -> int:
    """Run a command; the exit code."""
    parser = _parser()
    args, rest = parser.parse_known_args(argv)
    if rest and args.command != "import":
        parser.error(f"unrecognized arguments: {' '.join(rest)}")
    terminal = Terminal()
    try:
        texts.use(args.language or _system_language())
        if args.command == "init" and args.language is None:
            texts.use(_choose_language(terminal))
        setup = Setup(terminal, Project(_FOLDER), Compose(_FOLDER))
        if args.command == "init":
            return steps.init(setup)
        if args.command == "modules":
            return steps.switch_modules(setup, args.action, args.names)
        return steps.import_folder(setup, args.folder, rest)
    except (KeyboardInterrupt, EOFError):
        terminal.say()
        terminal.warn(t("Stopped."))
        return INTERRUPTED


if __name__ == "__main__":
    sys.exit(main())
