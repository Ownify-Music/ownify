"""Who may open the file manager.

The file manager believes the user name the gateway sends, so the gateway asks
here on every request. The Mini App is signed in by Telegram, a browser is
not: an administrator gets a ticket in the Mini App, the browser trades it
for a cookie. Whoever stops being an administrator is out with the next
request.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable

TICKET_SECONDS = 120
SESSION_SECONDS = 12 * 3600


class FileManagerAccess:
    """Tickets that work once, and the cookies they are traded for."""

    def __init__(
        self,
        secret: str,
        is_admin: Callable[[int], bool],
        clock: Callable[[], float] = time.time,
    ) -> None:
        # not the shared token itself: a cookie goes out of the house
        self._key = hashlib.sha256(f"ownify file manager:{secret}".encode()).digest()
        self._is_admin = is_admin
        self._clock = clock
        self._tickets: dict[str, tuple[int, float]] = {}

    def issue(self, telegram_user_id: int) -> str:
        """A ticket for one opening within two minutes."""
        now = self._clock()
        self._tickets = {
            ticket: value for ticket, value in self._tickets.items() if value[1] > now
        }
        ticket = secrets.token_urlsafe(32)
        self._tickets[ticket] = (telegram_user_id, now + TICKET_SECONDS)
        return ticket

    def redeem(self, ticket: str) -> str | None:
        """The value of the cookie for a ticket, once; ``None``: no such ticket."""
        user, until = self._tickets.pop(ticket, (0, 0.0))
        if until <= self._clock() or not self._is_admin(user):
            return None
        signed = f"{user}.{int(self._clock()) + SESSION_SECONDS}"
        return f"{signed}.{self._sign(signed)}"

    def user_of(self, cookie: str | None) -> int | None:
        """The administrator a cookie belongs to, if it is valid."""
        user, _, rest = (cookie or "").partition(".")
        until, _, signature = rest.partition(".")
        expected = self._sign(f"{user}.{until}")
        if not hmac.compare_digest(expected.encode(), signature.encode()):
            return None
        if int(until) <= self._clock() or not self._is_admin(int(user)):
            return None
        return int(user)

    def _sign(self, text: str) -> str:
        return hmac.new(self._key, text.encode(), hashlib.sha256).hexdigest()
