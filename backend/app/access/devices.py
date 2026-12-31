"""The devices a person is signed in on outside Telegram.

Somebody Telegram has signed in asks for a code and types it on the new
device, which gets a session of its own: a random token, shown once. The
database holds only hashes of codes and tokens. A code lives
:data:`CODE_MINUTES` and works once; a new one replaces the one before.
"""

from __future__ import annotations

import hashlib
import logging
import secrets
import uuid
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.people import People
from app.core.journal import record
from app.core.task_manager import TaskManager
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.models import Device

logger = logging.getLogger(__name__)

CODE_MINUTES = 10
# without what looks alike: 0 and O, 1, I and L
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
_CODE_LENGTH = 8
MAX_DEVICES = 20
MAX_NAME = 64
# a session is written down as used at most this often
_SEEN_EVERY = timedelta(hours=1)

# so many wrong codes within the time are told to the first administrator
GUESSES_TOLD = 100
_GUESSES_WITHIN = timedelta(minutes=10)

SIGNED_IN = "device_signed_in"
GUESSING = "device_codes_guessed"


class CodeInvalidError(Exception):
    """The code is unknown, used or too old."""


class TooManyDevicesError(Exception):
    """The person has :data:`MAX_DEVICES` already."""


@dataclass(frozen=True)
class NewCode:
    """A code as it is typed; it is not shown again."""

    code: str
    expires_at: str


@dataclass(frozen=True)
class NewDevice:
    """A device with its token, which is never shown again."""

    device_id: str
    token: str


@dataclass(frozen=True)
class Session:
    """Whom a token stands for."""

    device_id: str
    telegram_user_id: int


class Devices:
    """Lets devices in, says whose they are, and ends them."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        people: People,
        idle_days: int,
        notifier: TgNotifier,
        task_manager: TaskManager,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """``idle_days``: a session unused for so long ends; 0 = never."""
        self._session_factory = session_factory
        self._people = people
        self._idle = timedelta(days=idle_days) if idle_days else None
        self._notifier = notifier
        self._task_manager = task_manager
        self._clock = clock
        self._guesses: deque[datetime] = deque(maxlen=GUESSES_TOLD)
        self.on_ended: Callable[[str], None] | None = None

    async def new_code(self, telegram_user_id: int) -> NewCode:
        """A code for the next device of this person."""
        code = "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))
        now = self._clock()
        expires_at = _iso(now + timedelta(minutes=CODE_MINUTES))
        async with self._session_factory() as session:
            await repository.replace_device_code(
                session, _hash(code), telegram_user_id, expires_at, _iso(now)
            )
        half = _CODE_LENGTH // 2
        return NewCode(code=f"{code[:half]}-{code[half:]}", expires_at=expires_at)

    async def sign_in(
        self, code: str, name: str, kind: str, address: str | None
    ) -> NewDevice:
        """Trade a code for a session, and tell its owner."""
        code_hash = _hash("".join(filter(str.isalnum, code)).upper())
        now = _iso(self._clock())
        token = secrets.token_urlsafe(32)
        async with self._session_factory() as session:
            owner = await repository.owner_of_device_code(session, code_hash, now)
            if owner is None or not self._people.allowed(owner):
                await self._note_guess()
                raise CodeInvalidError
            await self._forget_idle(session)
            if await repository.count_devices(session, owner) >= MAX_DEVICES:
                raise TooManyDevicesError
            device = Device(
                id=uuid.uuid4().hex,
                telegram_user_id=owner,
                name=" ".join(name.split())[:MAX_NAME] or kind,
                kind=kind,
                token_hash=_hash(token),
                created_at=now,
                last_seen_at=now,
                last_address=address,
            )
            told = {
                "device_id": device.id,
                "name": device.name,
                "kind": kind,
                "address": address,
            }
            if not await repository.trade_device_code(session, code_hash, device):
                raise CodeInvalidError
        logger.info("user %s signed in on a new device (%s)", owner, kind)
        record("device", what="signed_in", kind=kind)
        await self._task_manager.spawn(
            f"devices:told:{told['device_id']}",
            self._notifier.notify(
                telegram_user_id=owner,
                notification_type=SIGNED_IN,
                request_id=f"device:{told['device_id']}",
                payload=told,
            ),
        )
        return NewDevice(device_id=str(told["device_id"]), token=token)

    async def session_of(self, token: str, address: str | None) -> Session | None:
        """Whom this token stands for; ``None`` when it ended or never was."""
        now = self._clock()
        async with self._session_factory() as session:
            device = await repository.device_of_token(session, _hash(token))
            if device is None:
                return None
            found = Session(device.id, device.telegram_user_id)
            unused = now - datetime.fromisoformat(device.last_seen_at)
            if self._idle is not None and unused > self._idle:
                await self._forget_idle(session)
                return None
            if unused >= _SEEN_EVERY:
                await repository.touch_device(session, device.id, _iso(now), address)
        return found

    async def all_of(self, telegram_user_id: int) -> list[Device]:
        """The person's devices, the last used first."""
        async with self._session_factory() as session:
            await self._forget_idle(session)
            return await repository.list_devices(session, telegram_user_id)

    async def end(self, device_id: str, telegram_user_id: int) -> bool:
        """Sign a device of this person out; ``False``: they have none such."""
        async with self._session_factory() as session:
            ended = await repository.delete_device(session, device_id, telegram_user_id)
        if ended:
            record("device", what="ended")
            if self.on_ended is not None:
                self.on_ended(device_id)
        return ended

    async def _forget_idle(self, session: AsyncSession) -> None:
        if self._idle is not None:
            await repository.delete_idle_devices(
                session, _iso(self._clock() - self._idle)
            )

    async def _note_guess(self) -> None:
        """Tell the first administrator when somebody tries codes in numbers."""
        now = self._clock()
        self._guesses.append(now)
        if (
            len(self._guesses) < GUESSES_TOLD
            or now - self._guesses[0] > _GUESSES_WITHIN
        ):
            return
        self._guesses.clear()
        logger.warning("%d wrong sign-in codes in a short time", GUESSES_TOLD)
        record("device", what="codes_guessed")
        for admin in self._people.admins[:1]:
            await self._task_manager.spawn(
                f"devices:guessed:{now.timestamp()}",
                self._notifier.notify(
                    telegram_user_id=admin,
                    notification_type=GUESSING,
                    request_id=GUESSING,
                    payload={"attempts": GUESSES_TOLD},
                ),
            )


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _iso(moment: datetime) -> str:
    """One width for every moment, so the texts compare like the moments."""
    return moment.isoformat(timespec="microseconds")
