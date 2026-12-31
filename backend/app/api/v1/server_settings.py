"""Settings of the whole server, for its administrators (bot and Mini App)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from app.access.people import People
from app.api.deps import (
    ensure_admin,
    get_people,
    get_server_settings,
    verify_internal_token,
    verify_tma_admin,
)
from app.core.problems import Problem, ProblemError
from app.server_settings.service import ServerSettings, ServerValues
from app.user_settings.service import InvalidSettingError

internal = APIRouter(tags=["settings"], dependencies=[Depends(verify_internal_token)])
tma = APIRouter(prefix="/tma", tags=["tma"], dependencies=[Depends(verify_tma_admin)])


class ServerSettingsResponse(BaseModel):
    """The settings of the server; ``defaults`` are the values of ``.env``."""

    values: dict[str, Any]
    defaults: dict[str, Any]
    customized: list[str]


class TmaServerSettingsPatch(BaseModel):
    """Changes by name; ``null`` restores the value of ``.env``."""

    changes: dict[str, Any]


class ServerSettingsPatch(TmaServerSettingsPatch):
    """The changes and who makes them."""

    telegram_user_id: int


@internal.get("/server-settings", response_model=ServerSettingsResponse)
async def read_server_settings(
    telegram_user_id: int = Query(...),
    people: People = Depends(get_people),
    settings: ServerSettings = Depends(get_server_settings),
) -> ServerSettingsResponse:
    ensure_admin(people, telegram_user_id)
    return _response(settings.view())


@internal.patch("/server-settings", response_model=ServerSettingsResponse)
async def change_server_settings(
    body: ServerSettingsPatch,
    people: People = Depends(get_people),
    settings: ServerSettings = Depends(get_server_settings),
) -> ServerSettingsResponse:
    ensure_admin(people, body.telegram_user_id)
    return await _update(settings, body.changes)


@tma.get("/server-settings", response_model=ServerSettingsResponse)
async def tma_read_server_settings(
    settings: ServerSettings = Depends(get_server_settings),
) -> ServerSettingsResponse:
    return _response(settings.view())


@tma.patch("/server-settings", response_model=ServerSettingsResponse)
async def tma_change_server_settings(
    body: TmaServerSettingsPatch,
    settings: ServerSettings = Depends(get_server_settings),
) -> ServerSettingsResponse:
    return await _update(settings, body.changes)


async def _update(
    settings: ServerSettings, changes: Mapping[str, Any]
) -> ServerSettingsResponse:
    try:
        return _response(await settings.update(changes))
    except InvalidSettingError as error:
        raise ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, Problem.INVALID_SETTING, str(error)
        ) from error


def _response(values: ServerValues) -> ServerSettingsResponse:
    return ServerSettingsResponse(
        values=values.values,
        defaults=values.defaults,
        customized=list(values.customized),
    )
