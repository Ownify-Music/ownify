"""Devices signed in outside Telegram: codes, sign-in, the list, the end.

The bot's routes name the acting user; the Mini App's take them from the
call. ``POST /tma/sign-in`` is for anybody who has a code.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.access.devices import CodeInvalidError, Devices, TooManyDevicesError
from app.api.deps import (
    get_devices,
    verify_internal_token,
    verify_telegram_user,
    verify_tma_user,
)
from app.api.device_schemas import (
    DeviceCodeAnswer,
    DeviceItem,
    DeviceList,
    SignedIn,
    SignIn,
)
from app.api.people_schemas import ActingUser
from app.api.sessions import (
    client_address,
    ensure_own_page,
    give_cookie,
    is_secure,
    take_cookie,
)
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser

internal = APIRouter(tags=["devices"], dependencies=[Depends(verify_internal_token)])
tma = APIRouter(prefix="/tma", tags=["tma"])


@internal.post(
    "/devices/codes",
    response_model=DeviceCodeAnswer,
    status_code=status.HTTP_201_CREATED,
)
async def create_code(
    body: ActingUser, devices: Devices = Depends(get_devices)
) -> DeviceCodeAnswer:
    """A code for a new device (bot ``/devices``, ``app.cli device-code``)."""
    return await _new_code(devices, body.telegram_user_id)


@internal.get("/devices", response_model=DeviceList)
async def list_devices(
    telegram_user_id: int = Query(...), devices: Devices = Depends(get_devices)
) -> DeviceList:
    """The devices of a person (bot)."""
    return await _list(devices, telegram_user_id)


@internal.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def end_device(
    device_id: str,
    telegram_user_id: int = Query(...),
    devices: Devices = Depends(get_devices),
) -> None:
    """Sign a device of this person out (bot)."""
    await _end(devices, device_id, telegram_user_id)


@tma.post(
    "/devices/codes",
    response_model=DeviceCodeAnswer,
    status_code=status.HTTP_201_CREATED,
)
async def tma_create_code(
    user: TmaUser = Depends(verify_telegram_user),
    devices: Devices = Depends(get_devices),
) -> DeviceCodeAnswer:
    """A code for a new device; only for who is in Telegram."""
    return await _new_code(devices, user.id)


@tma.get("/devices", response_model=DeviceList)
async def tma_devices(
    request: Request,
    user: TmaUser = Depends(verify_tma_user),
    devices: Devices = Depends(get_devices),
) -> DeviceList:
    """The person's own devices."""
    return await _list(devices, user.id, request.state.device_id)


@tma.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def tma_end_device(
    device_id: str,
    user: TmaUser = Depends(verify_tma_user),
    devices: Devices = Depends(get_devices),
) -> None:
    """Sign one of the person's own devices out."""
    await _end(devices, device_id, user.id)


@tma.post(
    "/sign-in",
    response_model=SignedIn,
    responses={204: {"description": "A browser: the session is in the cookie"}},
)
async def sign_in(
    request: Request, body: SignIn, devices: Devices = Depends(get_devices)
) -> Any:
    """Trade a code for a session: a cookie for a browser, else a token."""
    in_browser = body.kind == "browser"
    secure = False
    if in_browser:
        # another site must not sign a visitor in as somebody else
        ensure_own_page(request)
        secure = is_secure(request)
    try:
        device = await devices.sign_in(
            body.code, body.name, body.kind, client_address(request)
        )
    except CodeInvalidError:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.CODE_INVALID,
            "The code is wrong, used or too old",
        ) from None
    except TooManyDevicesError:
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.TOO_MANY_DEVICES,
            "Another device has to be signed out first",
        ) from None
    if not in_browser:
        return SignedIn(device_id=device.device_id, token=device.token)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    give_cookie(response, device.token, secure=secure)
    return response


@tma.post("/sign-out", status_code=status.HTTP_204_NO_CONTENT)
async def sign_out(
    request: Request,
    user: TmaUser = Depends(verify_tma_user),
    devices: Devices = Depends(get_devices),
) -> Response:
    """End the session that asks; nothing to end in Telegram."""
    if request.state.device_id is not None:
        await devices.end(request.state.device_id, user.id)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    take_cookie(response)
    return response


async def _new_code(devices: Devices, telegram_user_id: int) -> DeviceCodeAnswer:
    code = await devices.new_code(telegram_user_id)
    return DeviceCodeAnswer(code=code.code, expires_at=code.expires_at)


async def _list(
    devices: Devices, telegram_user_id: int, current: str | None = None
) -> DeviceList:
    return DeviceList(
        items=[
            DeviceItem(
                id=row.id,
                name=row.name,
                kind=row.kind,
                created_at=row.created_at,
                last_seen_at=row.last_seen_at,
                last_address=row.last_address,
                current=row.id == current,
            )
            for row in await devices.all_of(telegram_user_id)
        ]
    )


async def _end(devices: Devices, device_id: str, telegram_user_id: int) -> None:
    if not await devices.end(device_id, telegram_user_id):
        raise ProblemError(
            status.HTTP_404_NOT_FOUND,
            Problem.DEVICE_NOT_FOUND,
            "This device is not signed in",
        )
