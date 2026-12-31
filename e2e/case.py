"""What every end-to-end test has: the running stack and its people."""

from __future__ import annotations

import time
import unittest
from typing import ClassVar

from e2e.clients import (
    Backend,
    MiniApp,
    Navidrome,
    Outside,
    Person,
    eventually,
    launch_data,
)
from e2e.stack import OWNER, Stack

SETTLED = 1.5
TITLES = ["River", "Windows", "Station"]


class StackCase(unittest.TestCase):
    """One stack for the whole run (``python -m e2e`` starts it).

    The tests share it, so each uses music and people of its own names.
    """

    stack: ClassVar[Stack]

    @property
    def outside(self) -> Outside:
        return Outside(self.stack)

    @property
    def backend(self) -> Backend:
        return Backend(self.stack)

    @property
    def navidrome(self) -> Navidrome:
        return Navidrome(self.stack)

    def person(self, user_id: int = OWNER, language: str = "en") -> Person:
        return self.outside.person(user_id, language)

    def mini_app(self, user_id: int = OWNER, language: str = "en") -> MiniApp:
        return MiniApp(self.stack, user_id, language)

    def new_album(self, artist: str, album: str, suffix: str = "flac") -> str:
        """Three songs in the music folder, not yet known to Ownify."""
        folder = f"music/{artist}/{album}"
        self.outside.album(folder, artist, album, TITLES, suffix)
        time.sleep(SETTLED)  # a folder that has just changed is still being copied
        return folder

    def request_of(self, album: str, user_id: int = OWNER) -> dict:
        """The request an album belongs to, as soon as there is one."""

        def look() -> dict | None:
            for item in self.backend.requests(user_id):
                if item.get("album_name") == album:
                    return item
            return None

        return eventually(look, f"a request for “{album}”")

    def browse(self, spec: str, user_id: int = OWNER, **facts: str) -> None:
        """Run ``<spec>.spec.ts`` in a browser signed in as this person."""
        known = {"launch_data": launch_data(user_id), **facts}
        named = [
            part for key in known for part in ("-e", f"{key.upper()}={known[key]}")
        ]
        try:
            self.stack.compose(
                *("run", "--rm", "--no-deps", *named, "browser"),
                *("npx", "playwright", "test", f"{spec}.spec.ts"),
                capture=True,
            )
        except RuntimeError as error:
            self.fail(str(error))
