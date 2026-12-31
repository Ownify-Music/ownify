"""Whose request it is, and whose file: who may change what.

A file of the library may belong to requests of several people. Everything
that changes one — a deletion, a trim, a made file — asks here first.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Sequence
from http import HTTPStatus

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager
from app.db import repository
from app.db.models import Request
from app.db.statuses import TERMINAL_STATES

# the source of a request that a scan of the library made
LIBRARY_SOURCE = "library"


def ensure_owner(row: Request, telegram_user_id: int) -> None:
    """Reject the acting user with ``403`` unless they own the request row."""
    if row.telegram_user_id != telegram_user_id:
        raise ProblemError(
            HTTPStatus.FORBIDDEN,
            Problem.NOT_OWNER,
            "Request belongs to another user",
        )


async def requests_of_files(
    session_factory: async_sessionmaker[AsyncSession], paths: Collection[str]
) -> Sequence[Request]:
    """The requests that have a track with one of the files."""
    async with session_factory() as session:
        rows = await repository.list_tracks_of_files(session, paths)
        return await repository.list_requests_by_ids(
            session, {row.request_id for row in rows}
        )


def is_busy(
    request: Request, tasks: TaskManager, names: Iterable[Callable[[str], str]]
) -> bool:
    """Whether a request is under way, or a task reads or writes its files."""
    return request.status not in TERMINAL_STATES or any(
        tasks.is_running(name(request.id)) for name in names
    )


def may_change(
    requests: Iterable[Request],
    telegram_user_id: int,
    is_admin: Callable[[int], bool],
) -> bool:
    """Whether the files of ``requests`` are this person's alone, or theirs to run.

    What a scan of the library found was put there by who runs the server,
    whoever started the scan.
    """
    return is_admin(telegram_user_id) or all(
        request.telegram_user_id == telegram_user_id
        and request.source_type != LIBRARY_SOURCE
        for request in requests
    )
