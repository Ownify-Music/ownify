"""Whether a message is sent, sent without a sound, left out or held.

Every notification passes :class:`NotificationGate`, which knows the person's
settings: the kinds of messages they switched off and their quiet hours. A
change of a request's card makes no sound and passes at any hour; failures
and questions cannot be switched off. In the quiet hours a question comes
without a sound, and any other new message is held: the last one of each
request. A sign-in on a new device is told like a question.
:class:`MorningPost` sends what was held as one ``night_summary``.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.server_time import server_zone
from app.db import repository

logger = logging.getLogger(__name__)

MORNING_TASK = "notifications:morning"
NIGHT_SUMMARY = "night_summary"
QUIET_HOURS = "quiet_hours"
QUIET_OFF = "off"
# messages a summary names; the rest are counted
SUMMARY_MESSAGES = 20
_TICK_SECONDS = 60.0

# ``await values_of(telegram_user_id)``: the person's settings in force
ValuesOf = Callable[[int], Awaitable[Mapping[str, Any]]]


class Way(StrEnum):
    """What becomes of a message."""

    SEND = "send"
    SILENT = "silent"
    LEFT_OUT = "left_out"
    HELD = "held"


@dataclass(frozen=True)
class NotificationPreference:
    """Notification types a person can switch off with ``setting``.

    Switched off, they come only as a change of the request's card. With
    ``samples`` they are samples of a stream: without a card none is ever
    sent, and switched off only the one marked ``final`` changes the card.
    """

    setting: str
    types: frozenset[str]
    samples: bool = False


CORE_PREFERENCES = (
    NotificationPreference(
        "notify_lyrics",
        frozenset({"lyrics_started", "lyrics_completed", "lyrics_track_retried"}),
    ),
    NotificationPreference(
        "notify_scans",
        frozenset(
            {
                "library_scan_completed",
                "library_scan_finished",
                "inbox_import_completed",
                "silence_found",
            }
        ),
    ),
)


# messages about the safety of the person: not switched off, never held
CORE_QUESTIONS = frozenset({"device_signed_in", "device_codes_guessed"})


def is_quiet(hours: str, hour: int) -> bool:
    """Whether ``hour`` is within ``hours``: ``23-08``, or ``off``."""
    if hours == QUIET_OFF:
        return False
    start, _, end = hours.partition("-")
    first, last = int(start), int(end)
    if first < last:
        return first <= hour < last
    return hour >= first or hour < last


def _has_card(payload: Mapping[str, Any]) -> bool:
    return bool(payload.get("telegram_chat_id") and payload.get("telegram_message_id"))


class NotificationGate:
    """Decides about each message; what goes wrong here never stops one."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        values_of: ValuesOf,
        time_zone: str,
        *,
        preferences: Iterable[NotificationPreference] = (),
        questions: Collection[str] = (),
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """``preferences`` and ``questions`` are those of the extensions."""
        self._session_factory = session_factory
        self._values_of = values_of
        self._zone = server_zone(time_zone)
        self._preference_of = {
            name: preference
            for preference in (*CORE_PREFERENCES, *preferences)
            for name in preference.types
        }
        self._questions = CORE_QUESTIONS | frozenset(questions)
        self._clock = clock

    async def way(
        self,
        telegram_user_id: int,
        notification_type: str,
        request_id: str,
        payload: Mapping[str, Any],
        *,
        asked: bool = False,
    ) -> Way:
        """What to do with a message; one to hold is stored already.

        ``asked``: the person started it and waits for the answer, so it can
        neither be switched off nor held.
        """
        try:
            values = await self._values_of(telegram_user_id)
            if self._is_left_out(notification_type, payload, values, asked):
                return Way.LEFT_OUT
            if not self._is_quiet_now(values):
                return Way.SEND
            passes = (
                asked
                or notification_type in self._questions
                or _has_card(payload)
                or payload.get("reply_to_message_id") is not None
            )
            async with self._session_factory() as session:
                if passes:
                    await repository.forget_held_notification(
                        session, telegram_user_id, request_id
                    )
                    return Way.SILENT
                await repository.hold_notification(
                    session, telegram_user_id, request_id, notification_type, payload
                )
                return Way.HELD
        except Exception:  # noqa: BLE001 - better a message too many than none
            logger.warning(
                "settings of messages of user %s not applied",
                telegram_user_id,
                exc_info=True,
            )
            return Way.SEND

    async def is_quiet(self, telegram_user_id: int) -> bool:
        """Whether it is a quiet hour for this person."""
        return self._is_quiet_now(await self._values_of(telegram_user_id))

    def _is_left_out(
        self,
        notification_type: str,
        payload: Mapping[str, Any],
        values: Mapping[str, Any],
        asked: bool,
    ) -> bool:
        preference = self._preference_of.get(notification_type)
        if preference is None or asked:
            return False
        wanted = bool(values.get(preference.setting, True))
        if preference.samples:
            return not _has_card(payload) or not (wanted or payload.get("final"))
        return not wanted and not _has_card(payload)

    def _is_quiet_now(self, values: Mapping[str, Any]) -> bool:
        hours = str(values.get(QUIET_HOURS) or QUIET_OFF)
        return is_quiet(hours, self._clock().astimezone(self._zone).hour)


# ``await deliver(telegram_user_id=…, notification_type=…, request_id=…,
# payload=…)``: past the gate; ``False`` when the bot did not take it
Deliver = Callable[..., Awaitable[bool]]


class MorningPost:
    """Sends each person what was held once their quiet hours are over."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        gate: NotificationGate,
        deliver: Deliver,
        is_allowed: Callable[[int], bool],
    ) -> None:
        self._session_factory = session_factory
        self._gate = gate
        self._deliver = deliver
        self._is_allowed = is_allowed

    async def run(self) -> None:
        """Look every minute, also for hours that were changed meanwhile."""
        while True:
            try:
                await self.send_due()
            except Exception:  # noqa: BLE001 - the next look may work
                logger.exception("held messages were not sent")
            await asyncio.sleep(_TICK_SECONDS)

    async def send_due(self) -> None:
        async with self._session_factory() as session:
            people = await repository.list_people_with_held_notifications(session)
        for telegram_user_id in people:
            if not self._is_allowed(telegram_user_id):
                await self._send(telegram_user_id, told=True)
            elif not await self._gate.is_quiet(telegram_user_id):
                await self._send(telegram_user_id)

    async def _send(self, telegram_user_id: int, *, told: bool = False) -> None:
        """One summary; what the bot did not take stays for the next look.

        ``told``: nothing is sent, the messages are only forgotten.
        """
        async with self._session_factory() as session:
            held = await repository.list_held_notifications(session, telegram_user_id)
            told = told or await self._deliver(
                telegram_user_id=telegram_user_id,
                notification_type=NIGHT_SUMMARY,
                request_id=NIGHT_SUMMARY,
                payload={
                    "messages": [
                        {"type": row.type, "payload": row.payload}
                        for row in held[:SUMMARY_MESSAGES]
                    ],
                    "more": max(0, len(held) - SUMMARY_MESSAGES),
                },
            )
            if told:
                await repository.forget_held_notifications(session, held)
