"""A small HTTP client: JSON and forms, with the standard library."""

from __future__ import annotations

import http.cookiejar
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any, NamedTuple


class UnreachableError(Exception):
    """Nobody answered."""


class Answer(NamedTuple):
    status: int
    body: bytes

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def json(self) -> Any:
        """The body as JSON; ``None`` when it is something else."""
        try:
            return json.loads(self.body)
        except ValueError:
            return None

    def text(self) -> str:
        return self.body.decode("utf-8", "replace")


class Web:
    """Calls below one address; remembers cookies.

    Errors never name the address: it may hold a token.
    """

    def __init__(
        self,
        base: str = "",
        headers: Mapping[str, str] | None = None,
        *,
        local: bool = False,
    ) -> None:
        self._base = base.rstrip("/")
        self._headers = {"User-Agent": "Ownify-setup", **(headers or {})}
        handlers: list[urllib.request.BaseHandler] = [
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        ]
        if local:
            # a proxy of the environment does not know the containers
            handlers.append(urllib.request.ProxyHandler({}))
        self._opener = urllib.request.build_opener(*handlers)

    def call(
        self,
        method: str,
        path: str,
        *,
        body: Any = None,
        form: Mapping[str, str] | None = None,
        timeout: float = 15.0,
    ) -> Answer:
        """
        Raises:
            UnreachableError: there was no answer.
        """
        headers = dict(self._headers)
        data = None
        if form is not None:
            data = urllib.parse.urlencode(form).encode()
        elif body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self._base + path, data=data, headers=headers, method=method
        )
        try:
            with self._opener.open(request, timeout=timeout) as response:
                return Answer(response.status, response.read())
        except urllib.error.HTTPError as error:
            with error:
                return Answer(error.code, error.read())
        except (OSError, ValueError) as error:
            reason = getattr(error, "reason", None) or type(error).__name__
            raise UnreachableError(str(reason)) from None

    def get(self, path: str, **options: Any) -> Answer:
        return self.call("GET", path, **options)

    def post(self, path: str, body: Any = None, **options: Any) -> Answer:
        return self.call("POST", path, body=body, **options)

    def put(self, path: str, body: Any = None, **options: Any) -> Answer:
        return self.call("PUT", path, body=body, **options)

    def wait(
        self,
        path: str,
        seconds: float = 90.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> bool:
        """Whether it answers within this time, whatever it says but 5xx."""
        until = time.monotonic() + seconds
        while True:
            try:
                if self.get(path, timeout=5.0).status < 500:
                    return True
            except UnreachableError:
                pass
            if time.monotonic() >= until:
                return False
            sleep(2.0)
