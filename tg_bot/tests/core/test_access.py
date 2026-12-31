"""Who the bot answers: ``.env``, the backend's list, and invitations."""

from datetime import datetime
from typing import Any

import pytest
from aiogram.types import Chat, Message, User

from app.core.access import ASK_AGAIN_SECONDS, FRESH_SECONDS, TRIES, AccessList
from app.core.backend_client import BackendError

NAMED, INVITED, STRANGER = 1, 2, 3
LINK = "/start inv_" + "x" * 32


class Backend:
    def __init__(self, *users: int) -> None:
        self.users = set(users)
        self.calls = 0
        self.down = False

    async def get_access(self) -> tuple[frozenset[int], frozenset[int]]:
        self.calls += 1
        if self.down:
            raise BackendError(None, "down")
        return frozenset(self.users), frozenset({NAMED})


class Clock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


def _access(backend: Any) -> tuple[AccessList, Clock]:
    clock = Clock()
    return AccessList([NAMED], backend, clock), clock


async def test_the_people_of_the_settings_need_no_backend() -> None:
    backend = Backend()
    access, _ = _access(backend)
    assert await access.allows(NAMED)
    assert backend.calls == 0


async def test_an_invited_person_and_their_removal() -> None:
    backend = Backend(NAMED, INVITED)
    access, clock = _access(backend)
    assert await access.allows(INVITED)
    backend.users.discard(INVITED)
    assert await access.allows(INVITED)  # the answer is still fresh
    clock.now += FRESH_SECONDS
    assert not await access.allows(INVITED)


async def test_a_stranger_does_not_make_the_bot_ask_every_time() -> None:
    backend = Backend(NAMED)
    access, clock = _access(backend)
    for _ in range(5):
        assert not await access.allows(STRANGER)
    assert backend.calls == 1
    backend.users.add(STRANGER)
    clock.now += ASK_AGAIN_SECONDS
    assert await access.allows(STRANGER)


async def test_the_last_answer_counts_while_the_backend_is_silent() -> None:
    backend = Backend(NAMED, INVITED)
    access, clock = _access(backend)
    assert await access.allows(INVITED)
    backend.down = True
    clock.now += FRESH_SECONDS
    assert await access.allows(INVITED)


async def test_administrators_and_newcomers() -> None:
    access, _ = _access(Backend(NAMED))
    assert await access.is_admin(NAMED)
    assert not await access.is_admin(STRANGER)
    access.admit(STRANGER)
    assert await access.allows(STRANGER)


def _message(text: str, chat: str = "private") -> Message:
    return Message(
        message_id=1,
        date=datetime.now(),
        chat=Chat(id=STRANGER, type=chat),
        from_user=User(id=STRANGER, is_bot=False, first_name="T"),
        text=text,
    )


@pytest.mark.parametrize(
    ("text", "chat", "passes"),
    [
        (LINK, "private", True),
        (LINK.replace("/start", "/start@some_bot"), "private", True),
        (LINK, "group", False),
        ("/start", "private", False),
        ("/start library", "private", False),
        ("/start inv_short", "private", False),
        (f"{LINK} more", "private", False),
        ("hello", "private", False),
    ],
)
def test_only_an_invitation_passes(text: str, chat: str, passes: bool) -> None:
    access, _ = _access(None)
    assert access.may_try(_message(text, chat), STRANGER) is passes


def test_guessing_ends_soon() -> None:
    access, clock = _access(None)
    tries = [access.may_try(_message(LINK), STRANGER) for _ in range(TRIES + 2)]
    assert tries == [True] * TRIES + [False] * 2
    clock.now += 600
    assert access.may_try(_message(LINK), STRANGER)
