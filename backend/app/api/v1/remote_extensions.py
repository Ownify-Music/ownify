"""Actions of the modules' containers, for the bot and for the Mini App.

What a container offers comes from its manifest (:mod:`app.remote`); these
routes start its actions and show their jobs to the user who started them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    enforce_rate_limit,
    get_action_service,
    get_rate_limiter,
    get_remote_directory,
    get_remote_settings,
    get_user_settings_service,
    verify_internal_token,
    verify_tma_user,
)
from app.api.remote_schemas import (
    ActionStart,
    ActionTarget,
    ExtensionJobResponse,
    ExtensionJobsResponse,
    RemoteExtensionsResponse,
    RemoteExtensionView,
    RemoteSettingsPatch,
    TmaActionStart,
    TmaRemoteSettingsPatch,
    extension_view,
    job_response,
)
from app.core.problems import Problem, ProblemError
from app.core.rate_limiter import RateLimiter
from app.core.tma_auth import TmaUser
from app.remote.actions import ActionService, Origin, TargetRef
from app.remote.directory import RemoteDirectory
from app.remote.errors import ActionError
from app.remote.settings import RemoteSettings
from app.user_settings.service import InvalidSettingError, UserSettingsService

router = APIRouter()

_STATUS_OF = {
    Problem.EXTENSION_UNAVAILABLE: status.HTTP_503_SERVICE_UNAVAILABLE,
    Problem.INVALID_REQUEST: status.HTTP_422_UNPROCESSABLE_CONTENT,
    Problem.REQUEST_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    Problem.LIBRARY_ITEM_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    Problem.NAVIDROME_UNAVAILABLE: status.HTTP_502_BAD_GATEWAY,
}


class ActionStarter:
    """Starts an action for a user, within their rate limit."""

    def __init__(
        self,
        actions: ActionService = Depends(get_action_service),
        rate_limiter: RateLimiter | None = Depends(get_rate_limiter),
    ) -> None:
        self._actions = actions
        self._rate_limiter = rate_limiter

    async def start(
        self,
        telegram_user_id: int,
        name: str,
        action: str,
        target: ActionTarget | None,
        params: dict[str, Any],
        origin: Origin,
    ) -> ExtensionJobResponse:
        """The job, which may have ended already."""
        enforce_rate_limit(self._rate_limiter, "action", telegram_user_id)
        try:
            job = await self._actions.start(
                telegram_user_id,
                name,
                action,
                target=TargetRef(target.kind, target.id) if target else None,
                params=params,
                origin=origin,
            )
        except ActionError as error:
            raise ProblemError(
                _STATUS_OF[Problem(error.code)], error.code, error.detail
            ) from None
        return job_response(job)


class Containers:
    """What the containers offer a user, and the user's settings of them."""

    def __init__(
        self,
        directory: RemoteDirectory = Depends(get_remote_directory),
        settings: RemoteSettings = Depends(get_remote_settings),
        user_settings: UserSettingsService = Depends(get_user_settings_service),
    ) -> None:
        self._directory = directory
        self._settings = settings
        self._user_settings = user_settings

    async def list(self, telegram_user_id: int) -> RemoteExtensionsResponse:
        """Every container that answers."""
        manifests = self._directory.available()
        if not manifests:
            return RemoteExtensionsResponse(items=[])
        locale = await self._user_settings.locale_of(telegram_user_id)
        return RemoteExtensionsResponse(
            items=[
                extension_view(
                    manifest,
                    await self._settings.values(telegram_user_id, manifest),
                    locale,
                )
                for manifest in manifests
            ]
        )

    async def update(
        self, telegram_user_id: int, name: str, changes: dict[str, Any]
    ) -> RemoteExtensionView:
        """Store the user's values; ``422`` for one the setting cannot have."""
        manifest = self._directory.manifest(name)
        if manifest is None:
            raise ProblemError(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                Problem.EXTENSION_UNAVAILABLE,
                f"{name!r} does not answer",
            )
        try:
            values = await self._settings.update(telegram_user_id, manifest, changes)
        except InvalidSettingError as error:
            raise ProblemError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                Problem.INVALID_SETTING,
                str(error),
            ) from None
        locale = await self._user_settings.locale_of(telegram_user_id)
        return extension_view(manifest, values, locale)


@router.get(
    "/remote-extensions",
    response_model=RemoteExtensionsResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["remote-extensions"],
)
async def list_remote_extensions(
    telegram_user_id: int = Query(...), containers: Containers = Depends()
) -> RemoteExtensionsResponse:
    """The containers that answer: settings and actions for the bot."""
    return await containers.list(telegram_user_id)


@router.patch(
    "/remote-extensions/{name}/settings",
    response_model=RemoteExtensionView,
    dependencies=[Depends(verify_internal_token)],
    tags=["remote-extensions"],
)
async def patch_remote_settings(
    name: str, body: RemoteSettingsPatch, containers: Containers = Depends()
) -> RemoteExtensionView:
    """Change the acting user's settings of a container."""
    return await containers.update(body.telegram_user_id, name, body.values)


@router.get(
    "/tma/remote-extensions", response_model=RemoteExtensionsResponse, tags=["tma"]
)
async def tma_remote_extensions(
    user: TmaUser = Depends(verify_tma_user), containers: Containers = Depends()
) -> RemoteExtensionsResponse:
    """The containers that answer: settings and actions for the Mini App."""
    return await containers.list(user.id)


@router.patch(
    "/tma/remote-extensions/{name}/settings",
    response_model=RemoteExtensionView,
    tags=["tma"],
)
async def tma_patch_remote_settings(
    name: str,
    body: TmaRemoteSettingsPatch,
    user: TmaUser = Depends(verify_tma_user),
    containers: Containers = Depends(),
) -> RemoteExtensionView:
    """Change the Mini App user's settings of a container."""
    return await containers.update(user.id, name, body.values)


@router.post(
    "/remote-extensions/{name}/actions/{action}",
    response_model=ExtensionJobResponse,
    dependencies=[Depends(verify_internal_token)],
    tags=["remote-extensions"],
)
async def start_action(
    name: str, action: str, body: ActionStart, starter: ActionStarter = Depends()
) -> ExtensionJobResponse:
    """Start an action from the bot; its end comes as a notification."""
    return await starter.start(
        body.telegram_user_id, name, action, body.target, body.params, "bot"
    )


@router.post(
    "/tma/remote-extensions/{name}/actions/{action}",
    response_model=ExtensionJobResponse,
    tags=["tma"],
)
async def tma_start_action(
    name: str,
    action: str,
    body: TmaActionStart,
    user: TmaUser = Depends(verify_tma_user),
    starter: ActionStarter = Depends(),
) -> ExtensionJobResponse:
    """Start an action from the Mini App, which then asks for its job."""
    return await starter.start(
        user.id, name, action, body.target, body.params, "mini_app"
    )


@router.get(
    "/tma/remote-extensions/{name}/jobs",
    response_model=ExtensionJobsResponse,
    tags=["tma"],
)
async def tma_extension_jobs(
    name: str,
    action: str = Query(..., max_length=32),
    limit: int = Query(default=1, ge=1, le=20),
    user: TmaUser = Depends(verify_tma_user),
    actions: ActionService = Depends(get_action_service),
) -> ExtensionJobsResponse:
    """The user's latest jobs of an action."""
    jobs = await actions.jobs(user.id, name, action, limit)
    return ExtensionJobsResponse(items=[job_response(job) for job in jobs])


@router.get(
    "/tma/extension-jobs/{job_id}", response_model=ExtensionJobResponse, tags=["tma"]
)
async def tma_extension_job(
    job_id: str,
    user: TmaUser = Depends(verify_tma_user),
    actions: ActionService = Depends(get_action_service),
) -> ExtensionJobResponse:
    """One of the user's own jobs."""
    job = await actions.job(user.id, job_id)
    if job is None:
        raise ProblemError(
            status.HTTP_404_NOT_FOUND, Problem.REQUEST_NOT_FOUND, "Job not found"
        )
    return job_response(job)
