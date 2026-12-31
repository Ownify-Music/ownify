"""The bot and the first administrator."""

from __future__ import annotations

import re
import time
from typing import Any

from installer.project import split
from installer.setup import Setup
from installer.texts import t
from installer.web import UnreachableError

_API = "https://api.telegram.org"
_TOKEN = re.compile(r"\d+:[A-Za-z0-9_-]{30,}")
_PROXY = re.compile(r"(socks5|socks4|https?)://\S+")
# how long somebody may take to write to the bot
_WAIT_SECONDS, _POLL_SECONDS = 120, 20
# between polls that Telegram answers at once
_PAUSE_SECONDS = 2


class BadTokenError(Exception):
    """Telegram does not know this token."""


def _check_token(token: str) -> str | None:
    if _TOKEN.fullmatch(token):
        return None
    return t("A token looks like 123456789:ABC-DEF… — copy all of it from BotFather.")


def _check_proxy(address: str) -> str | None:
    if _PROXY.fullmatch(address):
        return None
    return t("An address looks like socks5://host:1080 or http://user:word@host:3128.")


def _check_ids(ids: str) -> str | None:
    if all(part.isdecimal() for part in split(ids)):
        return None
    return t("Numbers, separated by commas. @userinfobot tells you yours.")


def ask(setup: Setup) -> None:
    """Token, proxy and who has access."""
    terminal, root = setup.terminal, setup.project.root
    terminal.heading("Telegram")
    if not root.get("TELEGRAM_BOT_TOKEN"):
        terminal.say(
            t("Open @BotFather in Telegram, send /newbot and copy the token it gives.")
        )
    name = None
    while True:
        token = terminal.ask_secret(
            t("Token of the bot"),
            root.get("TELEGRAM_BOT_TOKEN"),
            check=_check_token,
            required=True,
        )
        try:
            name = bot_name(setup, token)
        except BadTokenError:
            terminal.warn(t("Telegram does not know this token."))
            continue
        except UnreachableError:
            _ask_proxy(setup)
        break
    root.set("TELEGRAM_BOT_TOKEN", token)
    if name:
        terminal.good(t("This is @{name}.", name=name))
        setup.left_to_do.append(
            t("Open https://t.me/{name} and send /start.", name=name)
        )
    _ask_people(setup, token, name)


def bot_name(setup: Setup, token: str) -> str:
    """The user name of the bot.

    Raises:
        BadTokenError: there is no such bot.
        UnreachableError: Telegram does not answer.
    """
    answer = setup.web(_API).get(f"/bot{token}/getMe")
    if answer.status in (401, 404):
        raise BadTokenError
    result = (answer.json() or {}).get("result") or {}
    if not result.get("username"):
        raise UnreachableError(str(answer.status))
    return str(result["username"])


def _ask_proxy(setup: Setup) -> None:
    terminal, bot = setup.terminal, setup.project.bot
    terminal.warn(t("Telegram cannot be reached from here, so the token is not tried."))
    terminal.say(t("Where Telegram is blocked, the bot needs a SOCKS or HTTP proxy."))
    proxy = terminal.ask(
        t("Address of the proxy (empty: none)"),
        bot.get("TELEGRAM_PROXY"),
        check=_check_proxy,
    )
    bot.set("TELEGRAM_PROXY", proxy)


def _ask_people(setup: Setup, token: str, name: str | None) -> None:
    terminal, root = setup.terminal, setup.project.root
    ids = root.get("TELEGRAM_ALLOWED_USER_IDS")
    if not ids and name:
        ids = _who_writes(setup, token, name) or ""
    ids = terminal.ask(
        t("Your Telegram id (several people: separated by commas, you first)"),
        ids,
        check=_check_ids,
        required=True,
    )
    root.set("TELEGRAM_ALLOWED_USER_IDS", ",".join(split(ids)))


def _who_writes(setup: Setup, token: str, name: str) -> str | None:
    """The id of whoever writes to the bot now, if that is the user."""
    terminal = setup.terminal
    terminal.say(
        t("Send any message to @{name} now, and your id is found by itself.", name=name)
    )
    web = setup.web(_API)
    seen: set[int] = set()
    until = time.monotonic() + _WAIT_SECONDS
    while time.monotonic() < until:
        try:
            answer = web.get(
                # nothing is confirmed: the bot gets these messages later
                f"/bot{token}/getUpdates?timeout={_POLL_SECONDS}",
                timeout=_POLL_SECONDS + 10,
            )
        except UnreachableError:
            return None
        if not answer.ok:
            # the bot runs already, or has a webhook
            return None
        for person in _senders((answer.json() or {}).get("result") or []):
            if person["id"] in seen:
                continue
            seen.add(person["id"])
            who = person.get("username") or person.get("first_name") or person["id"]
            if terminal.yes(t("{who} has written. Is this you?", who=who)):
                return str(person["id"])
        # a message that is not confirmed is sent again without any waiting
        time.sleep(_PAUSE_SECONDS)
    terminal.warn(t("Nobody has written. @userinfobot tells you your id."))
    return None


def _senders(updates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    messages = (update.get("message") or {} for update in updates)
    people = (message.get("from") or {} for message in messages)
    return [
        person for person in people if person.get("id") and not person.get("is_bot")
    ]
