"""The containers of the modules in the bot: their settings and their actions.

The backend tells which containers answer, with texts in the user's language.
Buttons name a setting or an action by a short digest instead of a position,
so an old button never does something else after a module changed.
"""

import hashlib
import logging
import re
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.backend_client import BackendClient, BackendError
from app.core.request_ids import REQUEST_ID_RE
from app.core.texts import plain

logger = logging.getLogger(__name__)

PREFIX = "rx:"
OPEN, BACK, START = "m", "b", "a"
MENU, SET, RESET = "c", "s", "d"
CACHE_SECONDS = 60.0
_LABEL_LIMIT = 40

Container = Mapping[str, Any]
Keyboard = list[list[InlineKeyboardButton]]

_CARD_RE = re.compile(
    rf"rx:([mba])([rt]):({REQUEST_ID_RE.pattern})(?::([0-9a-f]{{8}}))?"
)
_SETTING_RE = re.compile(r"rx:([csd]):([0-9a-f]{8})(?::(-?[0-9a-z]{1,12}))?")


def digest(*names: object) -> str:
    """A short name of ``names`` that fits into the data of a button."""
    text = "/".join(str(name) for name in names)
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def decode_card(data: str) -> tuple[str, bool, str, str] | None:
    """``(what, one track, request id, digest of the action)`` of a card's button."""
    found = _CARD_RE.fullmatch(data)
    if found is None:
        return None
    return found[1], found[2] == "t", found[3], found[4] or ""


def decode_setting_tap(data: str) -> tuple[str, str, str] | None:
    """``(what, digest, value)`` of a button of a container's settings."""
    found = _SETTING_RE.fullmatch(data)
    return (found[1], found[2], found[3] or "") if found else None


class RemoteContainers:
    """The containers that answer, remembered for a minute per user."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[int, tuple[float, list[Container]]] = {}

    async def get(
        self, client: BackendClient | None, user_id: int, *, fresh: bool = False
    ) -> list[Container]:
        """The containers of a user; empty when the backend does not say."""
        until, known = self._entries.get(user_id, (0.0, []))
        if not fresh and self._clock() < until:
            return known
        if client is None:
            return []
        try:
            answer = await client.list_remote_extensions(user_id)
        except BackendError as error:
            logger.warning("module containers not read: %s", error.detail)
            return []
        items = answer.get("items")
        known = list(items) if isinstance(items, list) else []
        self._entries[user_id] = (self._clock() + CACHE_SECONDS, known)
        return known

    def forget(self, user_id: int) -> None:
        """Read again next time: the language or a value changed."""
        self._entries.pop(user_id, None)


# ─── Actions on the final card ───────────────────────────────────────────────


def request_actions(
    containers: Iterable[Container], one_track: bool
) -> list[tuple[Container, Mapping[str, Any]]]:
    """The actions a finished request offers."""
    fitting = {"request", "track"} if one_track else {"request"}
    return [
        (container, action)
        for container in containers
        for action in container["actions"]
        if fitting & set(action["targets"])
    ]


def _card_button(
    text: str, what: str, one_track: bool, request_id: str, action: str = ""
) -> InlineKeyboardButton:
    data = f"{PREFIX}{what}{'t' if one_track else 'r'}:{request_id}"
    return InlineKeyboardButton(
        text=text, callback_data=f"{data}:{action}" if action else data
    )


def _action_buttons(
    containers: Iterable[Container], one_track: bool, request_id: str
) -> Keyboard:
    return [
        [
            _card_button(
                f"🧩 {action['label']}"[:_LABEL_LIMIT],
                START,
                one_track,
                request_id,
                digest(container["name"], action["id"]),
            )
        ]
        for container, action in request_actions(containers, one_track)
    ]


def card_rows(
    containers: Iterable[Container], one_track: bool, request_id: str
) -> Keyboard:
    """At most one row for a final card: the only action, or ``🧩 More``."""
    rows = _action_buttons(containers, one_track, request_id)
    if len(rows) <= 1:
        return rows
    return [[_card_button(plain("remote-more-button"), OPEN, one_track, request_id)]]


def with_rows(
    markup: InlineKeyboardMarkup | None, rows: Sequence[list[InlineKeyboardButton]]
) -> InlineKeyboardMarkup | None:
    """``markup`` with ``rows`` below its own instead of the containers' buttons."""
    own = [
        row
        for row in (markup.inline_keyboard if markup is not None else [])
        if not any((b.callback_data or "").startswith(PREFIX) for b in row)
    ]
    keyboard = [*own, *rows]
    return InlineKeyboardMarkup(inline_keyboard=keyboard) if keyboard else None


def opened_rows(
    containers: Iterable[Container], one_track: bool, request_id: str
) -> Keyboard:
    """Every action and ``‹ Back``."""
    rows = _action_buttons(containers, one_track, request_id)
    if not rows:
        return []
    back = _card_button(plain("settings-back-button"), BACK, one_track, request_id)
    return [*rows, [back]]


# ─── Settings ────────────────────────────────────────────────────────────────


def settings_rows(containers: Iterable[Container]) -> Keyboard:
    """A button on the main screen of `/settings` per container with settings."""
    return [
        [
            InlineKeyboardButton(
                text=f"🧩 {container['title']}"[:_LABEL_LIMIT],
                callback_data=f"{PREFIX}{MENU}:{digest(container['name'])}",
            )
        ]
        for container in containers
        if container["settings"]
    ]
