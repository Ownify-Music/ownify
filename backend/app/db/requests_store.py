"""Request rows: create, read, list and update.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``. Status writes are one
conditional ``UPDATE`` (``only_from`` / ``never_from``).
"""

from __future__ import annotations

import logging
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from app.core.journal import record
from app.db.models import Request, Track, _utc_now
from app.db.request_changes import tell_change

logger = logging.getLogger(__name__)


async def create_request(
    session: AsyncSession,
    telegram_user_id: int,
    source_type: str,
    source_url: str | None = None,
    text_query: str | None = None,
    *,
    telegram_chat_id: int | None = None,
    telegram_message_id: int | None = None,
    parent_request_id: str | None = None,
    status: str = "queued",
    request_type: str = "album",
    artist_name: str | None = None,
    album_name: str | None = None,
    track_title: str | None = None,
) -> Request:
    """Insert a new request (``queued`` unless told) and return the row."""
    request = Request(
        telegram_user_id=telegram_user_id,
        source_type=source_type,
        source_url=source_url,
        text_query=text_query,
        telegram_chat_id=telegram_chat_id,
        telegram_message_id=telegram_message_id,
        parent_request_id=parent_request_id,
        status=status,
        request_type=request_type,
        artist_name=artist_name,
        album_name=album_name,
        track_title=track_title,
    )
    session.add(request)
    await session.commit()
    await session.refresh(request)
    record("status", request_id=request.id, status=status)
    tell_change(session, request)
    return request


async def get_request(session: AsyncSession, request_id: str) -> Request | None:
    """Return a request by id, or ``None`` when it does not exist."""
    stmt = select(Request).where(Request.id == request_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_request_with_tracks(
    session: AsyncSession, request_id: str
) -> Request | None:
    """Return a request with its tracks eagerly loaded, or ``None``."""
    stmt = (
        select(Request)
        .where(Request.id == request_id)
        .options(selectinload(Request.tracks))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def list_child_requests(
    session: AsyncSession, parent_request_id: str
) -> list[Request]:
    """Return the playlist children of a parent request, oldest-first.

    Used by the request canceller to recurse into a playlist parent's
    children and by the playlist watcher to aggregate their progress.
    """
    stmt = (
        select(Request)
        .where(Request.parent_request_id == parent_request_id)
        .order_by(Request.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_requests_by_user_statuses(
    session: AsyncSession,
    telegram_user_id: int,
    statuses: Sequence[str],
) -> list[Request]:
    """Return a user's requests in any of the given statuses, newest-first."""
    stmt = (
        select(Request)
        .where(
            Request.telegram_user_id == telegram_user_id,
            Request.status.in_(statuses),
        )
        .order_by(Request.created_at.desc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_queue_requests(
    session: AsyncSession,
    telegram_user_id: int | None,
    active: Sequence[str],
    waiting: Sequence[str] = (),
) -> list[Request]:
    """The user's queue: requests in an ``active`` status, newest-first.

    ``None`` instead of a user: the queue of everybody.

    The parts of a playlist stand for themselves only once the playlist is
    finished; until then its own row counts them. A part in a ``waiting``
    status is always listed: the user has to see its question.
    """
    parent = aliased(Request)
    stmt = (
        select(Request)
        .outerjoin(parent, parent.id == Request.parent_request_id)
        .where(
            *(
                []
                if telegram_user_id is None
                else [Request.telegram_user_id == telegram_user_id]
            ),
            Request.status.in_(active),
            or_(
                parent.id.is_(None),
                parent.status.not_in(active),
                Request.status.in_(waiting),
            ),
        )
        .order_by(Request.created_at.desc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_requests_by_statuses(
    session: AsyncSession,
    statuses: list[str],
) -> list[Request]:
    """Return requests currently in any of the given statuses, oldest-first.

    The single recovery query: the startup ``RecoveryService`` loads every
    non-terminal row through it and re-drives the state machine from there.
    """
    stmt = (
        select(Request)
        .where(Request.status.in_(statuses))
        .order_by(Request.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_unfinished_requests_with_tracks(
    session: AsyncSession, terminal: Collection[str]
) -> list[Request]:
    """Every request not in a ``terminal`` status, with its tracks loaded."""
    stmt = (
        select(Request)
        .where(Request.status.not_in(list(terminal)))
        .options(selectinload(Request.tracks))
    )
    return list((await session.execute(stmt)).scalars().all())


async def delete_requests(session: AsyncSession, request_ids: Collection[str]) -> None:
    """Delete requests and their tracks, and commit."""
    if not request_ids:
        return
    ids = list(request_ids)
    await session.execute(delete(Track).where(Track.request_id.in_(ids)))
    await session.execute(delete(Request).where(Request.id.in_(ids)))
    await session.commit()


async def find_requests_with_resolved_metadata(
    session: AsyncSession,
    statuses: Sequence[str] | None = None,
) -> list[Request]:
    """Return requests carrying resolved artist/album names, newest-first.

    Candidates returned here are meant for tolerant name-based matching done
    by callers (case folding and punctuation stripping happen outside SQL).
    """
    stmt = select(Request).where(
        Request.artist_name.is_not(None),
        Request.album_name.is_not(None),
    )
    if statuses:
        stmt = stmt.where(Request.status.in_(statuses))
    stmt = stmt.order_by(Request.created_at.desc())
    return list((await session.execute(stmt)).scalars().all())


async def update_request_status(
    session: AsyncSession,
    request_id: str,
    status: str,
    error: str | None = None,
    *,
    error_code: str | None = None,
    error_params: Mapping[str, Any] | None = None,
    only_from: Collection[str] | None = None,
    never_from: Collection[str] | None = None,
    commit: bool = True,
) -> Request | None:
    """Persist a state transition (and optional error) on a request.

    The check and the write are ONE conditional ``UPDATE … WHERE id = :id``
    (plus ``status IN only_from`` / ``status NOT IN never_from`` when given),
    so a transition decided on an older snapshot can never overwrite a state
    another session wrote in the meantime — e.g. a webhook's ``imported``
    over a user's ``cancelled``.

    Args:
        session: Active database session.
        request_id: Request to transition.
        status: The new status.
        error: Optional error text stored alongside the status.
        error_code: The problem code of ``error``, stored with it.
        error_params: The params of the code.
        only_from: When set, the write happens only from one of these states.
        never_from: When set, the write never happens from these states
            (typically the sticky terminal states).
        commit: ``False`` leaves the transaction open so the caller can
            commit the transition together with further writes (and roll
            back on a refusal).

    Returns:
        The refreshed request, or ``None`` when the request does not exist or
        its current status is not allowed — nothing was written then.
    """
    values: dict[str, Any] = {"status": status, "updated_at": _utc_now()}
    if error is not None:
        values["error"] = error
        values["error_code"] = error_code
        values["error_params"] = dict(error_params) if error_params else None
    stmt = update(Request).where(Request.id == request_id)
    if only_from is not None:
        stmt = stmt.where(Request.status.in_(list(only_from)))
    if never_from:
        stmt = stmt.where(Request.status.not_in(list(never_from)))
    result = await session.execute(
        stmt.values(**values).execution_options(synchronize_session=False)
    )
    if not result.rowcount:
        return None
    if commit:
        await session.commit()
    record("status", request_id=request_id, status=status)
    request = await session.get(Request, request_id, populate_existing=True)
    if request is not None:
        tell_change(session, request, committed=commit)
    return request


async def update_request_resolution(
    session: AsyncSession,
    request_id: str,
    artist_name: str,
    album_name: str,
    *,
    request_type: str | None = None,
    track_title: str | None = None,
    expected_tracks: int | None = None,
    wanted_tracks: list[dict[str, Any]] | None = None,
    commit: bool = True,
) -> Request | None:
    """Persist resolved metadata.

    Keyword fields (``request_type``, ``track_title``, ``expected_tracks``
    and ``wanted_tracks``) are written only when provided — the row may
    already carry them from a previous run (a playlist album child gets its
    wanted tracks at creation). ``commit=False`` leaves the transaction open
    for the caller's further writes.
    """
    request = await get_request(session, request_id)
    if request is None:
        return None
    request.artist_name = artist_name
    request.album_name = album_name
    if request_type is not None:
        request.request_type = request_type
    if track_title is not None:
        request.track_title = track_title
    if expected_tracks is not None:
        request.expected_tracks = expected_tracks
    if wanted_tracks is not None:
        request.wanted_tracks = wanted_tracks
    request.updated_at = _utc_now()
    if commit:
        await session.commit()
    return request


async def update_request_quality(
    session: AsyncSession,
    request_id: str,
    audio_quality: str | None,
    lossy: bool,
) -> Request | None:
    """Persist the quality label and the lossy flag of the imported files."""
    request = await get_request(session, request_id)
    if request is None:
        return None
    request.audio_quality = audio_quality
    request.lossy = lossy
    request.updated_at = _utc_now()
    await session.commit()
    return request


async def update_request_telegram_message(
    session: AsyncSession,
    request_id: str,
    telegram_chat_id: int,
    telegram_message_id: int,
) -> Request | None:
    """Persist Living Status Card coordinates on a request."""
    request = await get_request(session, request_id)
    if request is None:
        return None
    request.telegram_chat_id = telegram_chat_id
    request.telegram_message_id = telegram_message_id
    request.updated_at = _utc_now()
    await session.commit()
    return request


async def update_request_playlist_meta(
    session: AsyncSession,
    request_id: str,
    playlist_name: str,
) -> Request | None:
    """Persist playlist parent metadata: ``request_type="playlist"`` + name.

    The playlist name is stored in ``album_name`` so the existing history and
    notification surfaces render the parent without special-casing.
    """
    request = await get_request(session, request_id)
    if request is None:
        return None
    request.request_type = "playlist"
    request.album_name = playlist_name
    request.updated_at = _utc_now()
    await session.commit()
    return request


async def update_request_gapless(
    session: AsyncSession,
    request_id: str,
    gapless_verified: int,
) -> Request | None:
    """Persist the continuous-album classification on a request row.

    ``gapless_verified`` is ``1`` (continuous), ``0`` (not continuous) or
    ``None`` (not analyzed / not classifiable).
    """
    request = await get_request(session, request_id)
    if request is None:
        return None
    request.gapless_verified = gapless_verified
    request.updated_at = _utc_now()
    await session.commit()
    return request
