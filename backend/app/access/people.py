"""The people of the server.

Everybody named in ``TELEGRAM_ALLOWED_USER_IDS`` has access, and everybody who
accepted an invitation. ``TELEGRAM_ADMIN_USER_IDS`` names the administrators;
empty means the first allowed id. :class:`People` keeps the rows of
``server_users`` in memory: every request asks it, and only this process
writes them.
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings, admin_user_ids, allowed_user_ids
from app.db import repository
from app.db.models import Invitation, ServerUser

logger = logging.getLogger(__name__)

INVITATION_DAYS = 7
MAX_NAME = 128
# the key of the bot's user name in ``server_state``
BOT_USERNAME = "bot_username"


class InvitationInvalidError(Exception):
    """The invitation is unknown, used, expired or revoked."""


class NotRemovableError(Exception):
    """The person is named in ``.env``: only a change there removes them."""


class UnknownPersonError(LookupError):
    """Nobody with this id has access."""


@dataclass(frozen=True)
class Person:
    """Somebody who has access."""

    telegram_user_id: int
    name: str | None
    username: str | None
    is_admin: bool
    # came by an invitation, so an administrator may remove them
    removable: bool
    joined_at: str | None


@dataclass(frozen=True)
class NewInvitation:
    """An invitation with its token, which is never shown again."""

    id: int
    token: str
    expires_at: str


class OwnLimits(NamedTuple):
    """In the order of :data:`LIMITS`."""

    requests_per_day: int | None = None
    active_requests: int | None = None
    llm_tokens_per_day: int | None = None


# columns of ``server_users``
LIMITS = ("max_requests_per_day", "max_active_requests", "max_llm_tokens_per_day")
NO_OWN = OwnLimits()


class People:
    """Answers who has access, and changes it."""

    def __init__(
        self,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession] | None = None,
    ) -> None:
        self._admins = admin_user_ids(settings)
        self._named = tuple(dict.fromkeys((*allowed_user_ids(settings), *self._admins)))
        self._session_factory = session_factory
        self._rows: dict[int, ServerUser] = {}
        self._bot_username: str | None = None
        self.on_removed: Callable[[int], None] | None = None

    async def load(self) -> None:
        """Read the people of the database."""
        async with self._sessions() as session:
            rows = await repository.list_server_users(session)
            self._bot_username = await repository.get_server_state(
                session, BOT_USERNAME
            )
        self._rows = {row.telegram_user_id: row for row in rows}

    # ─── Who ──────────────────────────────────────────────────────────────────

    def everyone(self) -> tuple[int, ...]:
        """The ids of ``.env``, then the invited people in their order."""
        invited = sorted(
            (row.joined_at, user_id)
            for user_id, row in self._rows.items()
            if row.joined_at and user_id not in self._named
        )
        return (*self._named, *(user_id for _joined, user_id in invited))

    def allowed(self, telegram_user_id: int) -> bool:
        """Whether this person may use the server."""
        if telegram_user_id in self._named:
            return True
        row = self._rows.get(telegram_user_id)
        return row is not None and row.joined_at is not None

    @property
    def admins(self) -> tuple[int, ...]:
        return self._admins

    def is_admin(self, telegram_user_id: int) -> bool:
        return telegram_user_id in self._admins

    def person(self, telegram_user_id: int) -> Person:
        """What is known of somebody with access; :class:`UnknownPersonError`."""
        if not self.allowed(telegram_user_id):
            raise UnknownPersonError(telegram_user_id)
        row = self._rows.get(telegram_user_id)
        return Person(
            telegram_user_id=telegram_user_id,
            name=row.name if row else None,
            username=row.username if row else None,
            is_admin=self.is_admin(telegram_user_id),
            removable=telegram_user_id not in self._named,
            joined_at=row.joined_at if row else None,
        )

    def name_of(self, telegram_user_id: int) -> str | None:
        """How this person is called, also after they were removed."""
        row = self._rows.get(telegram_user_id)
        return (row.name or row.username) if row else None

    def limits_of(self, telegram_user_id: int) -> OwnLimits:
        """Their own limits; ``None`` = the server's, 0 = none."""
        row = self._rows.get(telegram_user_id)
        return OwnLimits(*(getattr(row, name) for name in LIMITS)) if row else NO_OWN

    async def set_limits(
        self, telegram_user_id: int, limits: Mapping[str, int | None]
    ) -> None:
        """Change the given ones of :data:`LIMITS`."""
        self.person(telegram_user_id)
        await self._save(telegram_user_id, {name: limits[name] for name in limits})

    async def remember(
        self, telegram_user_id: int, name: str | None, username: str | None
    ) -> None:
        """Note how Telegram calls somebody with access (best effort)."""
        name = _short(name)
        username = _short(username)
        if not name or not self.allowed(telegram_user_id):
            return
        row = self._rows.get(telegram_user_id)
        if row is not None and (row.name, row.username) == (name, username):
            return
        try:
            await self._save(telegram_user_id, {"name": name, "username": username})
        except Exception:  # noqa: BLE001 - a name never stops an answer
            logger.warning("name of user %s not kept", telegram_user_id, exc_info=True)

    async def remove(self, telegram_user_id: int) -> None:
        """Take the access of somebody who came by an invitation."""
        if not self.person(telegram_user_id).removable:
            raise NotRemovableError(telegram_user_id)
        await self._save(telegram_user_id, {"joined_at": None})
        async with self._sessions() as session:
            # another invitation must not bring old sessions back
            await repository.delete_devices_of(session, telegram_user_id)
        if self.on_removed is not None:
            self.on_removed(telegram_user_id)
        logger.info("user %s has no access any more", telegram_user_id)

    @property
    def bot_username(self) -> str | None:
        """What links to the bot are made of; ``None`` until it started once."""
        return self._bot_username

    async def name_bot(self, username: str) -> None:
        async with self._sessions() as session:
            await repository.set_server_state(session, BOT_USERNAME, username)
        self._bot_username = username

    # ─── Invitations ──────────────────────────────────────────────────────────

    async def invite(self, created_by: int) -> NewInvitation:
        """A link for one person; only a hash of its token is kept."""
        token = secrets.token_urlsafe(24)
        expires_at = _iso(datetime.now(UTC) + timedelta(days=INVITATION_DAYS))
        async with self._sessions() as session:
            row = await repository.create_invitation(
                session, _hash(token), created_by, expires_at
            )
        return NewInvitation(id=row.id, token=token, expires_at=expires_at)

    async def open_invitations(self) -> list[Invitation]:
        """The invitations that still work, newest first."""
        async with self._sessions() as session:
            return await repository.list_open_invitations(session, _now())

    async def revoke(self, invitation_id: int) -> None:
        """Make an open invitation worthless."""
        async with self._sessions() as session:
            if not await repository.revoke_invitation(session, invitation_id, _now()):
                raise InvitationInvalidError

    async def accept(
        self, token: str, telegram_user_id: int, name: str | None, username: str | None
    ) -> bool:
        """Give access for a token; ``False`` when they had it already.

        Somebody who has access does not use the invitation up.
        """
        if self.allowed(telegram_user_id):
            return False
        async with self._sessions() as session:
            invited_by = await repository.use_invitation(
                session, _hash(token), telegram_user_id, _now()
            )
        if invited_by is None:
            raise InvitationInvalidError
        await self._save(
            telegram_user_id,
            {
                "name": _short(name),
                "username": _short(username),
                "joined_at": _now(),
                "invited_by": invited_by,
            },
        )
        logger.info("user %s accepted an invitation", telegram_user_id)
        return True

    # ─── Rows ─────────────────────────────────────────────────────────────────

    async def _save(self, telegram_user_id: int, values: Mapping[str, Any]) -> None:
        async with self._sessions() as session:
            self._rows[telegram_user_id] = await repository.save_server_user(
                session, telegram_user_id, values
            )

    def _sessions(self) -> AsyncSession:
        if self._session_factory is None:
            raise RuntimeError("the people of the database are not available here")
        return self._session_factory()


def display_names(people: People, user_ids: Iterable[int]) -> dict[int, str]:
    """Name by id for those whose name is known."""
    found = {user_id: people.name_of(user_id) for user_id in set(user_ids)}
    return {user_id: name for user_id, name in found.items() if name}


def _short(text: str | None) -> str | None:
    return " ".join((text or "").split())[:MAX_NAME] or None


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> str:
    return _iso(datetime.now(UTC))


def _iso(moment: datetime) -> str:
    """One width for every moment, so the texts compare like the moments."""
    return moment.isoformat(timespec="microseconds")
