"""Run the lyrics of finished requests again: all of them, some, or one track.

Every way in (the bot, the Mini App, the repeat of a failed request) ends
here. A run first claims the request with one conditional ``UPDATE``, so of
two taps one wins and the other gets ``409``; the claim, the reset of the
tracks and the new status card commit together
(:func:`~app.db.repository.commit_lyrics_reset`), and a refusal rolls all of
it back.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from http import HTTPStatus

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.owners import ensure_owner
from app.config import get_settings
from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager, lyrics_task
from app.db import repository
from app.db.lyrics_statuses import LYRICS_PENDING, LYRICS_UNTRANSLATED
from app.db.models import Request, Track
from app.db.repository import LyricsReset
from app.db.statuses import STATUS_PROCESSING_LYRICS, TERMINAL_STATES
from app.pipeline.request_pipeline import RequestPipeline

logger = logging.getLogger(__name__)

# "cancelled" is included: files may already be on disk, so a run from a
# cancelled request is a legitimate one (refused when there are no tracks).
_FINISHED_STATES = TERMINAL_STATES
_NOTHING = LyricsReset(reprocessed=0, skipped=0, stale_files=())


@dataclass(frozen=True)
class RerunOptions:
    """What the user asked for; ``None`` follows the settings."""

    target_language: str | None = None
    mode: str | None = None
    # also tracks that have a good result
    force: bool = False
    # only these tracks of the request, by row id
    tracks: Sequence[int] | None = None
    # also lyrics a user corrected by hand (one track only)
    replace_edited: bool = False

    def overrides(self) -> dict[str, str] | None:
        """The settings of this run alone, as the lyrics service takes them."""
        given = {"target_language": self.target_language, "mode": self.mode}
        return {name: value for name, value in given.items() if value} or None


@dataclass(frozen=True)
class Rerun:
    """An accepted run: how many tracks it touches."""

    request_id: str
    reprocessed: int
    skipped: int
    edited: int


class LyricsRerun:
    """Accepts or refuses a run, resets the tracks and schedules it."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        task_manager: TaskManager | None,
        pipeline: RequestPipeline | None,
    ) -> None:
        self._session_factory = session_factory
        self._task_manager = task_manager
        self._pipeline = pipeline

    async def request(
        self,
        row: Request,
        options: RerunOptions,
        *,
        card: tuple[int, int] | None = None,
    ) -> Rerun:
        """Run a request again; a playlist runs every finished child.

        ``card`` (chat, message) becomes the request's status card. A request
        without an imported track is refused instead of an empty run that
        would overwrite its status.
        """
        if row.request_type == "playlist":
            return await self._playlist(row, options)
        request_id = str(row.id)
        self._ensure_idle(request_id)
        _ensure_finished(row, "retranslate")
        async with self._session_factory() as session:
            if await repository.count_tracks_with_files(session, request_id) == 0:
                raise _no_tracks()
            claimed = await _claim(session, request_id)
            if claimed is None:
                raise _already_running()
            reset = await repository.reset_tracks_for_retranslate(
                session,
                request_id,
                force=options.force,
                translation_enabled=_translation_enabled(),
                only=options.tracks,
            )
            if reset.reprocessed == 0 and reset.blocked_untranslated:
                raise _translation_disabled()
            if card is not None:
                claimed.telegram_chat_id, claimed.telegram_message_id = card
            await repository.commit_lyrics_reset(session, reset)
        logger.info(
            "lyrics run accepted: request=%s force=%s reprocessed=%d skipped=%d",
            request_id,
            options.force,
            reset.reprocessed,
            reset.skipped,
        )
        await self._schedule(request_id, options)
        return Rerun(request_id, reset.reprocessed, reset.skipped, reset.edited)

    async def track(
        self,
        request_id: str,
        track_number: int,
        telegram_user_id: int,
        options: RerunOptions,
    ) -> int:
        """Run ONE track again and return the id of its row.

        The other tracks keep their status, and the lyrics service passes
        every track that is not ``pending``. The run closes with the
        notification of this track instead of the album's summary.
        """
        force = options.force or options.replace_edited
        async with self._session_factory() as session:
            row = await repository.get_request(session, request_id)
            if row is None:
                raise ProblemError(
                    HTTPStatus.NOT_FOUND, Problem.REQUEST_NOT_FOUND, "Request not found"
                )
            ensure_owner(row, telegram_user_id)
            self._ensure_idle(request_id)
            _ensure_finished(row, "retry lyrics")
            track = await repository.get_track_by_number(
                session, request_id, track_number
            )
            if track is None:
                raise ProblemError(
                    HTTPStatus.NOT_FOUND, Problem.TRACK_NOT_FOUND, "Track not found"
                )
            _ensure_retryable(track, force, options.replace_edited)
            track_id, was = track.id, track.lyrics_status
            if await _claim(session, request_id) is None:
                raise _already_running()
            reset = await repository.reset_track_for_retry(
                session, track_id, force, translation_enabled=_translation_enabled()
            )
            if reset is None:
                raise _up_to_date(was)
            await repository.commit_lyrics_reset(session, reset)
        logger.info(
            "lyrics run accepted: request=%s track=%d number=%d force=%s",
            request_id,
            track_id,
            track_number,
            options.force,
        )
        await self._schedule(request_id, options, track_id)
        return track_id

    async def _playlist(self, parent: Request, options: RerunOptions) -> Rerun:
        """Run every finished child of a playlist.

        Each child is claimed and reset on its own; one that runs, is not
        finished or has nothing to reset is passed over. The parent's own
        status does not change. ``409`` when no child has an imported track,
        or when only untranslated tracks were left while translation is off.
        """
        _ensure_finished(parent, "retranslate")
        async with self._session_factory() as session:
            children = await repository.list_child_requests(session, str(parent.id))
        outcomes = {
            str(child.id): await self._child(child, options) for child in children
        }
        resets = [reset for reset in outcomes.values() if reset is not None]
        if not resets:
            raise _no_tracks()
        scheduled = [
            child_id
            for child_id, reset in outcomes.items()
            if reset is not None and reset.reprocessed
        ]
        if not scheduled and any(reset.blocked_untranslated for reset in resets):
            raise _translation_disabled()
        for child_id in scheduled:
            await self._schedule(child_id, options)
        done = Rerun(
            str(parent.id),
            sum(reset.reprocessed for reset in resets),
            sum(reset.skipped for reset in resets),
            sum(reset.edited for reset in resets),
        )
        logger.info(
            "lyrics run accepted: playlist=%s children=%d reprocessed=%d",
            done.request_id,
            len(scheduled),
            done.reprocessed,
        )
        return done

    async def _child(self, child: Request, options: RerunOptions) -> LyricsReset | None:
        """Claim and reset one child; ``None`` when it has no tracks."""
        child_id = str(child.id)
        if child.status not in _FINISHED_STATES or self._is_running(child_id):
            return _NOTHING
        async with self._session_factory() as session:
            if await repository.count_tracks_with_files(session, child_id) == 0:
                return None
            if await _claim(session, child_id) is None:
                return _NOTHING
            reset = await repository.reset_tracks_for_retranslate(
                session,
                child_id,
                force=options.force,
                translation_enabled=_translation_enabled(),
            )
            if reset.reprocessed:
                await repository.commit_lyrics_reset(session, reset)
            # otherwise the session closes without a commit: the claim goes too
        return reset

    async def _schedule(
        self, request_id: str, options: RerunOptions, track_id: int | None = None
    ) -> None:
        if self._pipeline is None:
            logger.warning("no pipeline: the lyrics of %s will not run", request_id)
            return
        await self._pipeline.schedule_retranslate(
            request_id,
            options.overrides(),
            is_retranslate=True,
            single_track_id=track_id,
        )

    def _is_running(self, request_id: str) -> bool:
        return self._task_manager is not None and self._task_manager.is_running(
            lyrics_task(request_id)
        )

    def _ensure_idle(self, request_id: str) -> None:
        """Asked before the state: a run in progress is always reported as such."""
        if self._is_running(request_id):
            raise _already_running()


async def _claim(session: AsyncSession, request_id: str) -> Request | None:
    """Move a finished request into ``processing_lyrics``; ``None``: too late.

    The transaction stays open: the caller commits it with the reset.
    """
    return await repository.update_request_status(
        session,
        request_id,
        STATUS_PROCESSING_LYRICS,
        only_from=_FINISHED_STATES,
        commit=False,
    )


def _ensure_finished(row: Request, action: str) -> None:
    if row.status not in _FINISHED_STATES:
        raise ProblemError(
            HTTPStatus.CONFLICT,
            Problem.WRONG_STATE,
            f"Cannot {action}: request is in state '{row.status}'",
            params={"status": row.status},
        )


def _ensure_retryable(track: Track, force: bool, replace_edited: bool) -> None:
    """Refuse a track that is good already or that a user corrected."""
    if track.lyrics_edited_at and not replace_edited:
        raise ProblemError(
            HTTPStatus.CONFLICT,
            Problem.LYRICS_EDITED,
            "A user corrected these lyrics; the search would replace them",
        )
    status = track.lyrics_status or LYRICS_PENDING
    if status == LYRICS_UNTRANSLATED and not _translation_enabled():
        raise _translation_disabled()
    if not repository.can_retry_track(status, force):
        raise _up_to_date(status)


def _translation_enabled() -> bool:
    """The server-wide translation switch (``LYRICS_TRANSLATION_ENABLED``)."""
    return get_settings().lyrics_translation_enabled


def _already_running() -> ProblemError:
    return ProblemError(
        HTTPStatus.CONFLICT,
        Problem.ALREADY_RUNNING,
        "Lyrics pipeline already running for this request",
        params={"what": "lyrics"},
    )


def _no_tracks() -> ProblemError:
    return ProblemError(
        HTTPStatus.CONFLICT,
        Problem.NO_TRACKS,
        "Cannot retranslate: the request has no imported tracks",
    )


def _translation_disabled() -> ProblemError:
    return ProblemError(
        HTTPStatus.CONFLICT,
        Problem.TRANSLATION_DISABLED,
        "Translation is disabled on this server",
    )


def _up_to_date(status: str | None) -> ProblemError:
    return ProblemError(
        HTTPStatus.CONFLICT,
        Problem.UP_TO_DATE,
        f"Track lyrics are up to date (status: '{status or LYRICS_PENDING}')",
    )
