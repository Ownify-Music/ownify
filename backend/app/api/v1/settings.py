"""Per-user settings: the internal surface (bot) and the TMA surface.

Both read and change the acting user's own settings through
:class:`~app.user_settings.service.UserSettingsService`. The internal routes
take the acting user in the query / body (``X-Internal-Token``); the TMA
routes take it from the validated initData.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.access.people import People
from app.api.deps import (
    get_people,
    get_user_settings_service,
    verify_internal_token,
    verify_tma_user,
)
from app.api.user_schemas import (
    LocaleReport,
    LocaleResponse,
    SettingsPatch,
    SettingsResponse,
    TmaSettingsPatch,
)
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.user_settings.service import (
    EffectiveSettings,
    InvalidSettingError,
    SettingLockedError,
    UserSettingsService,
)

router = APIRouter(tags=["settings"])


@router.get(
    "/settings",
    response_model=SettingsResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def get_settings_internal(
    telegram_user_id: int = Query(...),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> SettingsResponse:
    """The acting user's effective settings (bot ``/settings``)."""
    return _response(await service.effective(telegram_user_id))


@router.patch(
    "/settings",
    response_model=SettingsResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def patch_settings_internal(
    body: SettingsPatch,
    service: UserSettingsService = Depends(get_user_settings_service),
) -> SettingsResponse:
    """Change the acting user's settings; ``null`` restores a default."""
    return await _update(service, body.telegram_user_id, body.changes())


@router.put(
    "/users/{telegram_user_id}/locale",
    response_model=LocaleResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def report_locale(
    telegram_user_id: int,
    body: LocaleReport,
    service: UserSettingsService = Depends(get_user_settings_service),
    people: People = Depends(get_people),
) -> LocaleResponse:
    """Record language and name Telegram reports; answer the one to write in.

    Nothing is recorded of a stranger, who may only open an invitation.
    """
    if not people.allowed(telegram_user_id):
        return LocaleResponse(locale=service.locale_for(body.language_code))
    await people.remember(telegram_user_id, body.name, body.username)
    return LocaleResponse(
        locale=await service.report_language(telegram_user_id, body.language_code)
    )


@router.get("/tma/settings", response_model=SettingsResponse)
async def get_settings_tma(
    user: TmaUser = Depends(verify_tma_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> SettingsResponse:
    """The Mini App user's effective settings (also the theme at start-up)."""
    return _response(await service.effective(user.id))


@router.patch("/tma/settings", response_model=SettingsResponse)
async def patch_settings_tma(
    body: TmaSettingsPatch,
    user: TmaUser = Depends(verify_tma_user),
    service: UserSettingsService = Depends(get_user_settings_service),
) -> SettingsResponse:
    """Change the Mini App user's settings; ``null`` restores a default."""
    return await _update(service, user.id, body.changes())


async def _update(
    service: UserSettingsService, telegram_user_id: int, changes: dict
) -> SettingsResponse:
    """Apply the changes; a locked setting is a ``409``, a bad one a ``422``."""
    try:
        effective = await service.update(telegram_user_id, changes)
    except SettingLockedError as error:
        raise ProblemError(status.HTTP_409_CONFLICT, error.code, str(error)) from error
    except InvalidSettingError as error:
        raise ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            Problem.INVALID_SETTING,
            str(error),
        ) from error
    return _response(effective)


def _response(effective: EffectiveSettings) -> SettingsResponse:
    """Map the domain result onto the API schema."""
    return SettingsResponse(
        values=effective.values,
        defaults=effective.defaults,
        customized=list(effective.customized),
        locked=effective.locked,
        recent_languages=list(effective.recent_languages),
    )
