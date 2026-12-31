"""Bodies and answers of the devices API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DeviceKind = Literal["browser", "program", "android"]


class DeviceCodeAnswer(BaseModel):
    """A code for a new device; it is not shown again."""

    code: str
    expires_at: str


class DeviceItem(BaseModel):
    """A device a person is signed in on."""

    id: str
    name: str
    kind: DeviceKind
    created_at: str
    # to the hour
    last_seen_at: str
    last_address: str | None = None
    # the one that asks
    current: bool = False


class DeviceList(BaseModel):
    items: list[DeviceItem]


class SignIn(BaseModel):
    """Body of ``POST /api/v1/tma/sign-in``."""

    # as it was typed: case, spaces and the dash do not matter
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(default="", max_length=256)
    kind: DeviceKind


class SignedIn(BaseModel):
    """What a program keeps; the token is not shown again."""

    device_id: str
    token: str
