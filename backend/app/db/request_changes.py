"""Tells whoever follows the requests that one is in another state.

A listener hears of a change only when it is committed, so what it reads then
is the new state; a change that is rolled back is never told.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.models import Request

logger = logging.getLogger(__name__)

_KEY = "request_changes"


@dataclass(frozen=True)
class RequestChange:
    """A request and the state it is in now."""

    id: str
    telegram_user_id: int
    status: str
    # the playlist it is a part of
    parent_id: str | None = None


Listener = Callable[[RequestChange], None]

_listeners: list[Listener] = []


def on_request_change(listener: Listener) -> Callable[[], None]:
    """Hand every change to ``listener``; the answer takes it away again."""
    _listeners.append(listener)

    def remove() -> None:
        if listener in _listeners:
            _listeners.remove(listener)

    return remove


def tell_change(
    session: AsyncSession, request: Request, *, committed: bool = True
) -> None:
    """Tell of the state of ``request``: now, or once ``session`` commits."""
    change = RequestChange(
        id=request.id,
        telegram_user_id=request.telegram_user_id,
        status=request.status,
        parent_id=request.parent_request_id,
    )
    if committed:
        _tell(change)
    else:
        session.info.setdefault(_KEY, []).append(change)


def _tell(change: RequestChange) -> None:
    for listener in tuple(_listeners):
        try:
            listener(change)
        except Exception:  # noqa: BLE001 - who follows never stops the work
            logger.exception("a follower of the requests failed")


@event.listens_for(Session, "after_commit")
def _committed(session: Any) -> None:
    for change in session.info.pop(_KEY, ()):
        _tell(change)


@event.listens_for(Session, "after_rollback")
def _rolled_back(session: Any) -> None:
    session.info.pop(_KEY, None)
