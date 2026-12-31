"""The services of the stack as the driver talks to them."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import ProxyHandler, Request, build_opener

from e2e.stack import BOT_TOKEN, OWNER, TOKEN, Stack

_open = build_opener(ProxyHandler({})).open


class RefusedError(Exception):
    """A service answered with an error status."""

    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"HTTP {status}: {body[:500]}")
        self.status = status


def call(
    method: str, url: str, body: Any = None, headers: dict[str, str] | None = None
) -> Any:
    """One JSON call; ``None`` for an empty answer."""
    data = None if body is None else json.dumps(body).encode()
    request = Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    try:
        with _open(request, timeout=60) as answer:
            raw = answer.read()
    except HTTPError as error:
        raise RefusedError(
            error.code, error.read().decode("utf-8", "replace")
        ) from None
    return json.loads(raw) if raw else None


def page(url: str) -> str:
    """The HTML behind an address."""
    with _open(url, timeout=60) as answer:
        return answer.read().decode("utf-8", "replace")


def eventually[T](
    look: Callable[[], T | None], what: str, seconds: float = 40, every: float = 0.3
) -> T:
    """The first answer of ``look`` that is not empty."""
    deadline = time.monotonic() + seconds
    while True:
        found = look()
        if found:
            return found
        if time.monotonic() > deadline:
            raise AssertionError(f"waited {seconds:.0f} s in vain for {what}")
        time.sleep(every)


class Outside:
    """The stand-in: what the world says and what it was asked."""

    def __init__(self, stack: Stack) -> None:
        self._url = f"http://127.0.0.1:{stack.port('stand-in')}/control"

    def say(self, name: str, value: Any) -> None:
        call("PUT", f"{self._url}/answers/{name}", {"value": value})

    def calls(self, part: str) -> list[dict[str, Any]]:
        return call("GET", f"{self._url}/calls?part={part}")

    def strangers(self) -> list[str]:
        return call("GET", f"{self._url}/strangers")

    # ─── Files of the volume ──────────────────────────────────────────────

    def album(
        self, folder: str, artist: str, album: str, titles: list[str], suffix="flac"
    ) -> list[str]:
        body = {"folder": folder, "artist": artist, "album": album, "titles": titles}
        return call("POST", f"{self._url}/music/album", {**body, "suffix": suffix})

    def files(self, folder: str) -> list[str]:
        return call("GET", f"{self._url}/music/files?folder={quote(folder)}")

    def tags(self, path: str) -> dict[str, list[str]]:
        return call("GET", f"{self._url}/music/tags?path={quote(path)}")

    def text(self, path: str) -> str:
        return call("GET", f"{self._url}/music/text?path={quote(path)}")

    # ─── Telegram ─────────────────────────────────────────────────────────

    def profile(self) -> dict[str, Any]:
        return call("GET", f"{self._url}/telegram/profile")

    def person(self, user_id: int, language: str = "en") -> Person:
        return Person(f"{self._url}/telegram", user_id, language)


class Person:
    """Somebody in a private chat with the bot."""

    def __init__(self, url: str, user_id: int, language: str) -> None:
        self._url = url
        self.id = user_id
        self._language = language
        self._read = 0

    def chat(self) -> list[dict[str, Any]]:
        return call("GET", f"{self._url}/chat/{self.id}")

    def write(self, text: str) -> None:
        """Send a message; ``sees`` then looks at what came after it."""
        self._read = max((item["message_id"] for item in self.chat()), default=0)
        body = {"user_id": self.id, "text": text, "language": self._language}
        call("POST", f"{self._url}/say", body)

    def sees(self, words: str, seconds: float = 40) -> dict[str, Any]:
        """The bot's newest message with ``words`` since the last ``write``."""

        def look() -> dict[str, Any] | None:
            for message in reversed(self.chat()):
                if message["message_id"] > self._read and words in message["text"]:
                    return message
            return None

        try:
            return eventually(look, f"“{words}” in the chat", seconds)
        except AssertionError as error:
            texts = [item["text"] for item in self.chat()[-5:]]
            raise AssertionError(f"{error}; the last messages: {texts}") from None

    def press(self, message: dict[str, Any], label: str) -> None:
        """Tap the button whose label contains ``label``."""
        shown = next(m for m in self.chat() if m["message_id"] == message["message_id"])
        for button in shown["buttons"]:
            if label in button["text"] and "callback_data" in button:
                body = {
                    "user_id": self.id,
                    "message_id": message["message_id"],
                    "data": button["callback_data"],
                    "language": self._language,
                }
                call("POST", f"{self._url}/press", body)
                return
        raise AssertionError(f"no button “{label}” among {shown['buttons']}")

    def alerts(self) -> list[str]:
        return [item.get("text", "") for item in call("GET", f"{self._url}/alerts")]


class Backend:
    """The backend's own address, as the bot uses it."""

    def __init__(self, stack: Stack) -> None:
        self._url = f"http://127.0.0.1:{stack.port('backend')}"

    def call(self, method: str, path: str, body: Any = None) -> Any:
        headers = {"X-Internal-Token": TOKEN}
        return call(method, f"{self._url}/api/v1{path}", body, headers)

    def health(self) -> dict[str, Any]:
        return call("GET", f"{self._url}/health")

    def requests(self, user_id: int) -> list[dict[str, Any]]:
        return self.call("GET", f"/requests?telegram_user_id={user_id}")["items"]

    def request(self, request_id: str, user_id: int = OWNER) -> dict[str, Any]:
        return self.call("GET", f"/requests/{request_id}?telegram_user_id={user_id}")

    def ends(
        self, request_id: str, user_id: int = OWNER, seconds: float = 60
    ) -> dict[str, Any]:
        """The request once nothing more happens to it."""
        over = ("completed", "completed_partial", "failed", "cancelled")

        def look() -> dict[str, Any] | None:
            request = self.request(request_id, user_id)
            return request if request["status"] in over else None

        try:
            return eventually(look, f"the end of request {request_id}", seconds)
        except AssertionError as error:
            state = self.request(request_id, user_id)["status"]
            raise AssertionError(f"{error}; it is {state}") from None


class MiniApp:
    """The Mini App's calls through the public gateway, signed like Telegram's."""

    def __init__(self, stack: Stack, user_id: int, language: str = "en") -> None:
        self._url = f"http://127.0.0.1:{stack.port('gateway')}/api/v1/tma"
        self._headers = {"X-Telegram-Init-Data": launch_data(user_id, language)}

    def call(self, method: str, path: str, body: Any = None) -> Any:
        return call(method, self._url + path, body, self._headers)

    @contextmanager
    def events(self, seconds: float = 40) -> Iterator[Iterator[tuple[str, Any]]]:
        """What the server tells while this is open."""
        request = Request(f"{self._url}/events", headers=self._headers)
        with _open(request, timeout=seconds) as answer:
            answer.readline()  # the stream is open now
            yield _events(answer)


def _events(lines: Iterable[bytes]) -> Iterator[tuple[str, Any]]:
    name = ""
    for line in lines:
        field, _, value = line.decode().strip().partition(": ")
        if field == "event":
            name = value
        elif field == "data":
            yield name, json.loads(value)


def launch_data(user_id: int, language: str = "en", *, token: str = BOT_TOKEN) -> str:
    """``initData`` signed with the bot's token."""
    person = {"id": user_id, "first_name": "Person", "language_code": language}
    fields = {
        "auth_date": str(int(time.time())),
        "query_id": secrets.token_hex(8),
        "user": json.dumps(person, separators=(",", ":")),
    }
    text = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
    key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    signature = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return urlencode({**fields, "hash": signature})


class Navidrome:
    """The player's API (Subsonic)."""

    _LOGIN = {"u": "e2e", "p": "e2e-password", "v": "1.16.1", "c": "e2e", "f": "json"}

    def __init__(self, stack: Stack) -> None:
        self._url = f"http://127.0.0.1:{stack.port('navidrome')}/navidrome"

    def create_admin(self) -> None:
        account = {"username": self._LOGIN["u"], "password": self._LOGIN["p"]}

        def attempt() -> bool:
            try:
                call("POST", f"{self._url}/auth/createAdmin", account)
            except OSError:
                return False
            return True

        eventually(attempt, "Navidrome")

    def ask(self, view: str, **params: Any) -> dict[str, Any]:
        query = urlencode({**self._LOGIN, **params})
        answer = call("GET", f"{self._url}/rest/{view}?{query}")["subsonic-response"]
        if answer["status"] != "ok":
            raise AssertionError(f"Navidrome refuses {view}: {answer}")
        return answer

    def album(self, name: str) -> dict[str, Any] | None:
        """An album with its songs, once Navidrome knows it."""
        found = self.ask("search3", query=name)["searchResult3"].get("album", [])
        for album in found:
            if album["name"] == name:
                return self.ask("getAlbum", id=album["id"])["album"]
        return None
