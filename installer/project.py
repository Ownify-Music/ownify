"""The folder of Ownify: its ``.env`` files and what is switched on."""

from __future__ import annotations

import secrets
from pathlib import Path

from installer.env_files import EnvFile

CORE_FILE = "docker-compose.yml"
_PLACES = (".env", "backend/.env", "tg_bot/.env")


def split(value: str, by: str = ",") -> list[str]:
    return [part.strip() for part in value.split(by) if part.strip()]


class Project:
    """What is set now, and what will be written."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self._files: dict[str, EnvFile] = {}
        for place in _PLACES:
            self.file(place)

    def file(self, place: str) -> EnvFile:
        """The file at ``place``, made from ``<place>.example`` if missing."""
        if place not in self._files:
            template = self.folder / f"{place}.example"
            self._files[place] = EnvFile(
                self.folder / place, template if template.exists() else None
            )
        return self._files[place]

    def forget(self, place: str) -> None:
        """Do not write this file after all."""
        self._files.pop(place, None)

    @property
    def root(self) -> EnvFile:
        return self.file(".env")

    @property
    def backend(self) -> EnvFile:
        return self.file("backend/.env")

    @property
    def bot(self) -> EnvFile:
        return self.file("tg_bot/.env")

    @property
    def is_new(self) -> bool:
        return not self.root.exists

    def generate(self, file: EnvFile, name: str) -> str:
        """The secret ``name``, made up when there is none."""
        if not file.get(name):
            file.set(name, secrets.token_hex(32))
        return file.get(name)

    # ─── Compose files, modules, profiles ─────────────────────────────────────

    def compose_files(self) -> list[str]:
        value = self.root.get("COMPOSE_FILE")
        separator = self.root.get("COMPOSE_PATH_SEPARATOR") or (
            ";" if ";" in value else ":"
        )
        return split(value, separator) or [CORE_FILE]

    def use_compose_file(self, name: str, on: bool) -> None:
        """Add or remove one file; the others keep their order."""
        files = self.compose_files()
        if on == (name in files):
            return
        files = [*files, name] if on else [file for file in files if file != name]
        self.root.set("COMPOSE_PATH_SEPARATOR", ":")
        self.root.set("COMPOSE_FILE", ":".join(files))

    def modules(self) -> list[str]:
        return split(self.root.get("ENABLED_EXTENSIONS"))

    def use_module(self, name: str, on: bool) -> None:
        self._switch("ENABLED_EXTENSIONS", name, on)

    def profiles(self) -> list[str]:
        return split(self.root.get("COMPOSE_PROFILES"))

    def use_profile(self, name: str, on: bool) -> None:
        self._switch("COMPOSE_PROFILES", name, on)

    def _switch(self, variable: str, name: str, on: bool) -> None:
        values = split(self.root.get(variable))
        if on == (name in values):
            return
        values = [*values, name] if on else [one for one in values if one != name]
        self.root.set(variable, ",".join(values))

    # ─── Writing ──────────────────────────────────────────────────────────────

    def changes(self) -> dict[str, list[str]]:
        """The names that change, by file; a file that is new is there anyway."""
        return {
            place: file.changed()
            for place, file in self._files.items()
            if file.needs_writing()
        }

    def write(self) -> None:
        for file in self._files.values():
            if file.needs_writing():
                file.write()
