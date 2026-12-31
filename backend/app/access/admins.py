"""Messages that concern the server, not one person."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.access.people import People
from app.core.tg_notifier import TgNotifier


class AdminNotice:
    """Sends a message to every administrator."""

    def __init__(self, notifier: TgNotifier, people: People) -> None:
        self._notifier = notifier
        self._people = people

    async def __call__(
        self, notification_type: str, request_id: str, payload: Mapping[str, Any]
    ) -> bool:
        """Whether at least one of them was reached."""
        reached = False
        for user_id in self._people.admins:
            reached |= await self._notifier.notify(
                telegram_user_id=user_id,
                notification_type=notification_type,
                request_id=request_id,
                payload=payload,
            )
        return reached
