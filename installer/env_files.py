"""Reading and changing ``.env`` files in place.

Comments, order and the lines nobody asked about stay as they are. Values are
written the way docker compose reads them back.
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
# no sign that compose or a shell would read differently
_PLAIN = re.compile(r"[A-Za-z0-9_@%+=:,./*()?&~-]*")
_ESCAPES = {"n": "\n", "r": "\r", "t": "\t"}


def quoted(value: str) -> str:
    """``value`` as it has to stand in the file.

    Raises:
        ValueError: it has a line break.
    """
    if "\n" in value or "\r" in value:
        raise ValueError("a value has one line")
    if _PLAIN.fullmatch(value):
        return value
    if "'" not in value and "\\" not in value:
        return f"'{value}'"
    escaped = re.sub(r'(["\\$])', r"\\\1", value)
    return f'"{escaped}"'


def unquoted(text: str) -> str:
    """The value of what stands behind the ``=``."""
    text = text.strip()
    if text.startswith("'"):
        end = text.find("'", 1)
        return text[1:end] if end > 0 else text
    if text.startswith('"'):
        match = re.match(r'"((?:[^"\\]|\\.)*)"', text)
        if match is None:
            return text
        return re.sub(
            r"\\(.)", lambda m: _ESCAPES.get(m[1], m[1]), match[1], flags=re.DOTALL
        )
    return re.split(r"\s+#", " " + text, maxsplit=1)[0].strip()


class EnvFile:
    """One ``.env`` file, or its template while there is none."""

    def __init__(self, path: Path, template: Path | None = None) -> None:
        self.path = path
        self.exists = path.exists()
        source = path if self.exists else template
        text = "" if source is None else source.read_text(encoding="utf-8-sig")
        self._before = self._values(text.splitlines()) if self.exists else {}
        self._lines = text.splitlines()
        self._newline = "\n"
        if self.exists and b"\r\n" in path.read_bytes():
            self._newline = "\r\n"

    @staticmethod
    def _values(lines: list[str]) -> dict[str, str]:
        found = (_LINE.match(line) for line in lines)
        # the last one counts, as for compose
        return {match[1]: unquoted(match[2]) for match in found if match}

    def get(self, name: str) -> str:
        """The value; empty when it is not there."""
        return self._values(self._lines).get(name, "")

    def __contains__(self, name: str) -> bool:
        return name in self._values(self._lines)

    def set(self, name: str, value: str) -> None:
        """Change the value where it stands, else add it at the end."""
        if name in self and self.get(name) == value:
            return
        line = f"{name}={quoted(value)}"
        places = [
            number
            for number, old in enumerate(self._lines)
            if (match := _LINE.match(old)) and match[1] == name
        ]
        if places:
            self._lines[places[-1]] = line
            return
        if self._lines and self._lines[-1].strip():
            self._lines.append("")
        self._lines.append(line)

    def changed(self) -> list[str]:
        """The names whose values are others than on the disk."""
        now = self._values(self._lines)
        return [
            name
            for name, value in now.items()
            if (value if self.exists else (value or None)) != self._before.get(name)
        ]

    def needs_writing(self) -> bool:
        return not self.exists or bool(self.changed())

    def write(self) -> None:
        """Write it whole or not at all; a new file is for its owner only."""
        content = self._newline.join([*self._lines, ""])
        mode = self.path.stat().st_mode & 0o777 if self.exists else 0o600
        handle, name = tempfile.mkstemp(prefix=".env-", dir=self.path.parent)
        new = Path(name)
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="") as file:
                file.write(content)
            new.chmod(mode)
            if self.exists:
                _keep_owner(self.path, new)
            new.replace(self.path)
        except BaseException:
            new.unlink(missing_ok=True)
            raise
        self.exists = True
        self._before = self._values(self._lines)


def _keep_owner(old: Path, new: Path) -> None:
    if not hasattr(os, "chown"):
        return
    was = old.stat()
    try:
        os.chown(new, was.st_uid, was.st_gid)
    except PermissionError:
        # somebody else's file: it becomes ours, as with an editor
        return
