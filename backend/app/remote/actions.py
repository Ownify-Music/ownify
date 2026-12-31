"""Actions of the containers: starting them, their reports and their end.

A job is written before the container is called, so its first report finds
it. It ends by the container's answer, by a report, or by silence: nothing a
container does or fails to do leaves a job running for good.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.problems import Problem
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.models import ExtensionJob
from app.remote.client import (
    RemoteClient,
    RemoteError,
    RemoteRefusedError,
    RemoteUnavailableError,
)
from app.remote.directory import RemoteDirectory
from app.remote.errors import ActionError
from app.remote.protocol import (
    Action,
    ActionCall,
    JobReport,
    Manifest,
    Result,
    Target,
    TargetKind,
    text_in,
)
from app.remote.targets import TargetResolver, requested_track

logger = logging.getLogger(__name__)

SWEEP_TASK = "remote:jobs"
SWEEP_SECONDS = 60.0
KEPT_JOBS = 20
MAX_PARAMS_BYTES = 8 * 1024

Origin = Literal["bot", "mini_app"]
ReportOutcome = Literal["taken", "finished", "unknown"]


@dataclass(frozen=True)
class TargetRef:
    """What the user pointed at."""

    kind: TargetKind
    id: str


def _now() -> datetime:
    return datetime.now(UTC)


class ActionService:
    """Starts the containers' actions and keeps the state of their jobs."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        directory: RemoteDirectory,
        client: RemoteClient,
        targets: TargetResolver,
        notifier: TgNotifier,
        *,
        locale_of: Callable[[int], Awaitable[str]],
        settings_of: Callable[[int, Manifest], Awaitable[dict[str, Any]]],
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self._session_factory = session_factory
        self._directory = directory
        self._client = client
        self._targets = targets
        self._notifier = notifier
        self._locale_of = locale_of
        self._settings_of = settings_of
        self._clock = clock
        # a double tap must find the job of the first one
        self._starting = asyncio.Lock()
        # ``(person, job id, state)``
        self.on_changed: Callable[[int, str, str], None] | None = None

    # --- starting -----------------------------------------------------------

    async def start(
        self,
        telegram_user_id: int,
        extension: str,
        action_id: str,
        *,
        target: TargetRef | None,
        params: Mapping[str, Any],
        origin: Origin,
    ) -> ExtensionJob:
        """Ask the container; the same action already running is returned.

        Raises:
            ActionError: the container is down, has no such action, or the
                target or the parameters do not fit it.
        """
        manifest, action = self._action(extension, action_id)
        _check(action, target, params)
        facts = None
        if target is not None:
            facts = await self._targets.resolve(
                target.kind, target.id, telegram_user_id, files=action.files
            )
            if target.kind not in action.targets:
                facts = requested_track(facts)
        async with self._starting:
            job, is_new = await self._job(
                telegram_user_id, extension, action, target, params, origin
            )
        if not is_new:
            return job
        self._told(job)
        call = ActionCall(
            job_id=job.id,
            locale=await self._locale_of(telegram_user_id),
            settings=await self._settings_of(telegram_user_id, manifest),
            target=facts,
            params=dict(params),
        )
        await self._call(extension, action_id, call)
        async with self._session_factory() as session:
            return await repository.get_extension_job(session, job.id) or job

    def _action(self, extension: str, action_id: str) -> tuple[Manifest, Action]:
        manifest = self._directory.manifest(extension)
        action = manifest.action(action_id) if manifest is not None else None
        if manifest is None or action is None:
            raise ActionError(
                Problem.EXTENSION_UNAVAILABLE,
                f"{extension!r} does not offer {action_id!r} now",
            )
        return manifest, action

    async def _job(
        self,
        telegram_user_id: int,
        extension: str,
        action: Action,
        target: TargetRef | None,
        params: Mapping[str, Any],
        origin: Origin,
    ) -> tuple[ExtensionJob, bool]:
        """The running job of the same action, or a new one."""
        kind, target_id = (target.kind, target.id) if target else (None, None)
        async with self._session_factory() as session:
            running = await repository.list_extension_jobs(
                session,
                telegram_user_id,
                extension,
                action.id,
                state=repository.JOB_RUNNING,
            )
            for job in running:
                if (job.target_kind, job.target_id, job.params) == (
                    kind,
                    target_id,
                    dict(params),
                ):
                    return job, False
            job = await repository.create_extension_job(
                session,
                extension=extension,
                action=action.id,
                telegram_user_id=telegram_user_id,
                target_kind=kind,
                target_id=target_id,
                params=dict(params),
                origin=origin,
                notify=origin == "bot" or action.notify,
                timeout_seconds=action.timeout_seconds,
            )
            return job, True

    async def _call(self, extension: str, action_id: str, call: ActionCall) -> None:
        address = self._directory.address(extension)
        assert address is not None  # it has a manifest
        try:
            result = await self._client.start(address, action_id, call)
        except RemoteRefusedError as error:
            message = Result(message=str(error)) if str(error) else None
            await self._fail(call.job_id, Problem.EXTENSION_REFUSED, message)
        except RemoteUnavailableError as error:
            logger.warning("extension %r: %s", extension, error)
            self._directory.report_failure(extension)
            await self._fail(call.job_id, Problem.EXTENSION_UNAVAILABLE)
        except RemoteError as error:
            logger.warning("extension %r: %s", extension, error)
            await self._fail(call.job_id, Problem.EXTENSION_FAILED)
        else:
            if result is not None:
                await self._finish(call.job_id, result)

    # --- reports ------------------------------------------------------------

    async def report(
        self, extension: str, job_id: str, report: JobReport
    ) -> ReportOutcome:
        """Take what a container says about its job."""
        async with self._session_factory() as session:
            job = await repository.get_extension_job(session, job_id)
        if job is None or job.extension != extension:
            return "unknown"
        if report.result is not None:
            taken = await self._finish(job_id, report.result)
        elif report.error is not None:
            message = report.error.message
            taken = await self._fail(
                job_id,
                Problem.EXTENSION_FAILED,
                Result(message=message) if message else None,
            )
        else:
            progress = report.model_dump(
                include={"progress", "note"}, exclude_none=True
            )
            taken = await self._update(job_id, progress)
        return "taken" if taken else "finished"

    async def previous(
        self, extension: str, job_id: str, limit: int
    ) -> list[Result] | None:
        """Results of the same user's earlier jobs; ``None`` = not its job."""
        async with self._session_factory() as session:
            job = await repository.get_extension_job(session, job_id)
            if job is None or job.extension != extension:
                return None
            jobs = await repository.list_extension_jobs(
                session,
                job.telegram_user_id,
                extension,
                job.action,
                state=repository.JOB_DONE,
                limit=limit,
            )
        return [Result.model_validate(item.result or {}) for item in jobs]

    # --- the user's jobs ----------------------------------------------------

    async def job(self, telegram_user_id: int, job_id: str) -> ExtensionJob | None:
        """One of the user's own jobs."""
        async with self._session_factory() as session:
            job = await repository.get_extension_job(session, job_id)
        return job if job and job.telegram_user_id == telegram_user_id else None

    async def jobs(
        self, telegram_user_id: int, extension: str, action: str, limit: int
    ) -> list[ExtensionJob]:
        """The user's latest jobs of an action, newest first."""
        async with self._session_factory() as session:
            return await repository.list_extension_jobs(
                session, telegram_user_id, extension, action, limit=limit
            )

    # --- the end of a job ---------------------------------------------------

    async def _update(self, job_id: str, values: Mapping[str, Any]) -> bool:
        async with self._session_factory() as session:
            if not await repository.update_running_extension_job(
                session, job_id, values
            ):
                return False
            job = await repository.get_extension_job(session, job_id)
        if job is not None:
            self._told(job)
        return True

    def _told(self, job: ExtensionJob) -> None:
        if self.on_changed is not None:
            self.on_changed(job.telegram_user_id, job.id, job.state)

    async def _finish(self, job_id: str, result: Result) -> bool:
        return await self._end(
            job_id,
            {"state": repository.JOB_DONE, "progress": 100, "result": _stored(result)},
        )

    async def _fail(
        self, job_id: str, code: Problem, result: Result | None = None
    ) -> bool:
        return await self._end(
            job_id,
            {
                "state": repository.JOB_FAILED,
                "error_code": str(code),
                "result": _stored(result) if result else None,
            },
        )

    async def _end(self, job_id: str, values: Mapping[str, Any]) -> bool:
        if not await self._update(job_id, values):
            return False
        async with self._session_factory() as session:
            job = await repository.get_extension_job(session, job_id)
        if job is not None and job.notify:
            await self._tell(job)
        return True

    async def _tell(self, job: ExtensionJob) -> None:
        """Say in the bot how the job ended."""
        result = job.result or {}
        locale = await self._locale_of(job.telegram_user_id)
        manifest = self._directory.manifest(job.extension)
        await self._notifier.notify(
            telegram_user_id=job.telegram_user_id,
            notification_type="extension_job_finished",
            request_id=f"job:{job.id}",
            payload={
                "extension": job.extension,
                "title": text_in(manifest.title, locale) if manifest else job.extension,
                "state": job.state,
                "message": result.get("message"),
                "error_code": job.error_code,
                "open_path": (result.get("open") or {}).get("path"),
                "reply_to_message_id": await self._card_of(job),
            },
        )

    async def _card_of(self, job: ExtensionJob) -> int | None:
        """The message in the chat whose button started the job."""
        if job.origin != "bot" or job.target_kind != "request" or not job.target_id:
            return None
        async with self._session_factory() as session:
            request = await repository.get_request(session, job.target_id)
        return request.telegram_message_id if request is not None else None

    # --- silence ------------------------------------------------------------

    async def sweep(self) -> None:
        """Fail the jobs nobody reports about; forget the old ones."""
        async with self._session_factory() as session:
            silent = await repository.list_silent_extension_jobs(session, self._clock())
        for job_id in silent:
            logger.warning("extension job %s: no report in time", job_id)
            await self._fail(job_id, Problem.EXTENSION_TIMEOUT)
        async with self._session_factory() as session:
            await repository.prune_extension_jobs(session, KEPT_JOBS)

    async def run(self) -> None:
        """Sweep every minute for as long as the backend lives."""
        while True:
            try:
                await self.sweep()
            except Exception:  # noqa: BLE001 - the next sweep may work
                logger.exception("extension jobs: the sweep failed")
            await asyncio.sleep(SWEEP_SECONDS)


def _stored(result: Result) -> dict[str, Any]:
    return result.model_dump(mode="json", exclude_none=True)


def _check(action: Action, target: TargetRef | None, params: Mapping[str, Any]) -> None:
    kind = target.kind if target else None
    fits = kind in action.targets if action.targets else kind is None
    # a request of one track counts as the track
    fits = fits or (kind == "request" and "track" in action.targets)
    if not fits:
        raise ActionError(
            Problem.INVALID_REQUEST, f"{action.id!r} cannot be done to {kind}"
        )
    if len(json.dumps(dict(params), ensure_ascii=False).encode()) > MAX_PARAMS_BYTES:
        raise ActionError(Problem.INVALID_REQUEST, "the parameters are too long")


__all__ = ["SWEEP_TASK", "ActionService", "Origin", "Target", "TargetRef"]
