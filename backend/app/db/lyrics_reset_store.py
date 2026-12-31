"""Forgetting what a track's lyrics came to, so that a run does it again.

The lyrics files of the tracks go only after the commit
(:func:`commit_lyrics_reset`).
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.lyrics_edits_store import forget_lyrics_edits
from app.db.lyrics_statuses import (
    LYRICS_FAILED,
    LYRICS_INSTRUMENTAL,
    LYRICS_NOT_FOUND,
    LYRICS_PENDING,
    LYRICS_TRANSLATED_LOW_QUALITY,
    LYRICS_UNTRANSLATED,
)
from app.db.models import Track, _utc_now

logger = logging.getLogger(__name__)

# Track lyrics statuses a selective (force=false) retranslate reprocesses.
# ``instrumental`` is deliberately absent: there is nothing to translate and
# a re-run would re-detect the same emptiness, so instrumental tracks are
# never reset — not even by a forced reset.
_RETRANSLATE_RESET_STATUSES = frozenset(
    {
        LYRICS_PENDING,
        LYRICS_NOT_FOUND,
        LYRICS_FAILED,
        LYRICS_TRANSLATED_LOW_QUALITY,
        LYRICS_UNTRANSLATED,
    }
)


def can_retry_track(
    lyrics_status: str | None,
    force: bool = False,
    *,
    translation_enabled: bool = True,
) -> bool:
    """Whether a lyrics re-run is allowed for a track in ``lyrics_status``.

    The single rule shared by the album retranslate and the single-track
    retry: an ``instrumental`` track is never reprocessed (there is nothing
    to translate), an ``untranslated`` track is not reprocessed while
    translation is switched off on the server (the run could only write the
    same original again), a selective run (``force=false``) only reprocesses
    tracks in :data:`_RETRANSLATE_RESET_STATUSES`, and a forced run
    reprocesses every other status — including a fully ``translated`` one.
    """
    status = lyrics_status or "pending"
    if status == LYRICS_INSTRUMENTAL:
        return False
    if status == LYRICS_UNTRANSLATED and not translation_enabled:
        return False
    return force or status in _RETRANSLATE_RESET_STATUSES


@dataclass(frozen=True)
class LyricsReset:
    """Outcome of a lyrics reset that is not committed yet.

    ``stale_files`` are the lyrics files the reset tracks pointed at. They
    are deleted only by :func:`commit_lyrics_reset`, AFTER the commit: a
    failed commit (e.g. ``SQLITE_BUSY``) leaves both the rows and the files
    as they were, so no row ever points at a deleted file.
    """

    reprocessed: int
    skipped: int
    stale_files: tuple[str, ...]
    blocked_untranslated: int = 0
    # tracks left as they are because a user corrected their lyrics
    edited: int = 0


async def commit_lyrics_reset(session: AsyncSession, reset: LyricsReset) -> None:
    """Commit the session, then delete the reset's stale lyrics files.

    The files are removed on a worker thread; a commit error propagates and
    nothing is deleted.
    """
    await session.commit()
    if reset.stale_files:
        await asyncio.to_thread(remove_lyrics_files, reset.stale_files)


def remove_lyrics_files(paths: Collection[str]) -> None:
    """Delete lyrics files from disk, tolerating absence (blocking)."""
    for path in paths:
        _remove_lyrics_file(path)


def _remove_lyrics_file(path: str) -> None:
    """Delete a stale lyrics file from disk, tolerating absence."""
    try:
        os.remove(path)
    except FileNotFoundError:
        return
    except OSError as error:
        logger.warning("failed to remove lyrics file %s: %s", path, error)
        return
    logger.info("removed lyrics file %s (track reset for retranslate)", path)


def _clear_lyrics(track: Track) -> None:
    """Return a track's lyrics state to ``pending`` (row only)."""
    track.lyrics_status = "pending"
    track.lyrics_kind = None
    track.lyrics_file_path = None
    track.lyrics_edited_at = None
    track.updated_at = _utc_now()


async def reset_track_for_retry(
    session: AsyncSession,
    track_id: int,
    force: bool = False,
    *,
    translation_enabled: bool = True,
) -> LyricsReset | None:
    """Reset ONE track's lyrics state so the pipeline reprocesses it.

    The single-track counterpart of :func:`reset_tracks_for_retranslate`:
    every other track of the request is left untouched, which makes the
    scheduled pipeline (whose idempotency skips tracks that are not
    ``pending``) process exactly this one.

    Nothing is committed or deleted here: the caller commits through
    :func:`commit_lyrics_reset`, which then deletes the old lyrics file so a
    kind change never leaves two candidates for the same basename.

    Returns:
        The pending :class:`LyricsReset` (one reprocessed track); ``None``
        when the track vanished or :func:`can_retry_track` rejects its
        current status.
    """
    track = await session.get(Track, track_id)
    if track is None or not can_retry_track(
        track.lyrics_status, force, translation_enabled=translation_enabled
    ):
        return None
    stale = (track.lyrics_file_path,) if track.lyrics_file_path else ()
    if track.lyrics_edited_at and track.lyrics_file_path:
        await forget_lyrics_edits(session, track.lyrics_file_path)
    _clear_lyrics(track)
    return LyricsReset(reprocessed=1, skipped=0, stale_files=stale)


async def reset_tracks_for_retranslate(
    session: AsyncSession,
    request_id: str,
    force: bool = False,
    *,
    translation_enabled: bool = True,
    only: Collection[int] | None = None,
) -> LyricsReset:
    """Reset track lyrics state so the pipeline reprocesses them.

    Args:
        session: Active database session.
        request_id: Request whose tracks are being reset.
        force: When true, every retryable track of the request is reset;
            otherwise only tracks whose ``lyrics_status`` is ``pending``,
            ``not_found``, ``failed``, ``translated_low_quality`` or
            ``untranslated`` — ``translated`` tracks stay untouched.
            ``instrumental`` tracks are NEVER reset in either mode: there is
            nothing to translate and a re-run would re-detect the same
            emptiness. Neither are tracks whose lyrics a user corrected.
        translation_enabled: The server-wide translation switch; while it is
            off ``untranslated`` tracks are left alone in either mode.
        only: Ids of the tracks that may be reset; ``None`` = all of them.

    Returns:
        The pending :class:`LyricsReset`: the number of tracks reset to
        ``pending``, the number left untouched, the lyrics files the reset
        tracks owned, how many ``untranslated`` tracks the switched-off
        translation kept out of the reset, and how many corrected ones there
        were.

    Every reprocessed track gets ``lyrics_status = "pending"`` and loses
    ``lyrics_kind`` / ``lyrics_file_path``. Nothing is committed or deleted
    here: the caller commits through :func:`commit_lyrics_reset`, which then
    deletes the old files.
    """
    stmt = (
        select(Track).where(Track.request_id == request_id).order_by(Track.track_number)
    )
    tracks = list((await session.execute(stmt)).scalars().all())
    chosen = [track for track in tracks if only is None or track.id in only]
    retryable = [
        track
        for track in chosen
        if can_retry_track(
            track.lyrics_status, force, translation_enabled=translation_enabled
        )
    ]
    targets = [track for track in retryable if not track.lyrics_edited_at]
    blocked = 0
    if not translation_enabled:
        blocked = sum(
            1 for track in chosen if track.lyrics_status == LYRICS_UNTRANSLATED
        )
    stale = tuple(track.lyrics_file_path for track in targets if track.lyrics_file_path)
    for track in targets:
        _clear_lyrics(track)
    return LyricsReset(
        reprocessed=len(targets),
        skipped=len(tracks) - len(targets),
        stale_files=stale,
        blocked_untranslated=blocked,
        edited=len(retryable) - len(targets),
    )
