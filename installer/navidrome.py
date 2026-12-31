"""The first administrator of Navidrome."""

from __future__ import annotations

import secrets

from installer.setup import Setup
from installer.texts import t
from installer.web import UnreachableError

_ADDRESS = "http://127.0.0.1:4533/navidrome"


def ask(setup: Setup) -> None:
    """Name and password: for the player and for Ownify."""
    terminal, backend = setup.terminal, setup.project.backend
    terminal.heading("Navidrome")
    terminal.say(
        t("Navidrome plays the music. Its administrator is created with this name.")
    )
    name = terminal.ask(
        t("Name"), backend.get("NAVIDROME_USER") or "admin", required=True
    )
    current = backend.get("NAVIDROME_PASSWORD")
    password = terminal.ask_secret(
        t("Password (empty: a random one)") if not current else t("Password"), current
    )
    if not password:
        password = secrets.token_urlsafe(12)
        terminal.say(t("It stands in backend/.env as NAVIDROME_PASSWORD."))
    backend.set("NAVIDROME_USER", name)
    backend.set("NAVIDROME_PASSWORD", password)


def after_start(setup: Setup) -> None:
    """Create the administrator where there is no user yet, then sign in."""
    terminal, backend = setup.terminal, setup.project.backend
    account = {
        "username": backend.get("NAVIDROME_USER"),
        "password": backend.get("NAVIDROME_PASSWORD"),
    }
    web = setup.web(_ADDRESS, local=True)
    try:
        if not web.wait("/ping"):
            raise UnreachableError("no answer")
        # refused as soon as there is a user
        created = web.post("/auth/createAdmin", account).ok
        signed_in = created or web.post("/auth/login", account).ok
    except UnreachableError:
        terminal.warn(t("Navidrome does not answer: docker compose logs navidrome"))
        return
    if created:
        terminal.good(t("Navidrome has its administrator."))
    elif signed_in:
        terminal.good(t("Navidrome accepts the name and the password."))
    else:
        terminal.warn(
            t(
                "Navidrome has users already and refuses this name and password. "
                "Run ./ownify init again with the right ones."
            )
        )
