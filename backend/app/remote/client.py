"""Requests to a container: its token, deadlines and size limits."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from app.remote.protocol import (
    MAX_RESULT_BYTES,
    TOKEN_HEADER,
    ActionAnswer,
    ActionCall,
    Event,
    Manifest,
    Refusal,
    Result,
)

MANIFEST_TIMEOUT = 5.0
ACTION_TIMEOUT = 15.0
EVENT_TIMEOUT = 10.0


@dataclass(frozen=True)
class RemoteAddress:
    """Where a container is and the token both sides show."""

    name: str
    url: str
    token: str


class RemoteError(Exception):
    """A container did not do what it was asked for."""


class RemoteUnavailableError(RemoteError):
    """No answer, or a server error: the container may be down."""


class RemoteInvalidError(RemoteError):
    """An answer that breaks the contract."""


class RemoteRefusedError(RemoteError):
    """The container says no; the message is for the user."""


class RemoteClient:
    """The calls of the core to any container."""

    def __init__(self, http_client: httpx.AsyncClient) -> None:
        self._http = http_client

    async def manifest(self, address: RemoteAddress) -> Manifest:
        """``GET /manifest``; its name must be the one it is enabled under."""
        status, body = await self._call(address, "GET", "/manifest", MANIFEST_TIMEOUT)
        if status != 200:
            raise RemoteInvalidError(f"GET /manifest answered {status}")
        manifest = _parse(Manifest, body)
        if manifest.name != address.name:
            raise RemoteInvalidError(f"the manifest is of {manifest.name!r}")
        return manifest

    async def start(
        self, address: RemoteAddress, action: str, call: ActionCall
    ) -> Result | None:
        """``POST /actions/{action}``; ``None`` = accepted, reports follow."""
        status, body = await self._call(
            address, "POST", f"/actions/{action}", ACTION_TIMEOUT, call
        )
        if status == 202:
            return None
        if status == 200:
            return _parse(ActionAnswer, body).result
        try:
            message = _parse(Refusal, body).message
        except RemoteInvalidError:
            message = ""
        raise RemoteRefusedError(message)

    async def send(self, address: RemoteAddress, event: Event) -> None:
        """``POST /events``."""
        status, _ = await self._call(address, "POST", "/events", EVENT_TIMEOUT, event)
        if status >= 300:
            raise RemoteInvalidError(f"POST /events answered {status}")

    async def _call(
        self,
        address: RemoteAddress,
        method: str,
        path: str,
        timeout: float,
        body: BaseModel | None = None,
    ) -> tuple[int, bytes]:
        """One request; a transport failure or a ``5xx`` is "unavailable"."""
        request = self._http.build_request(
            method,
            f"{address.url}{path}",
            headers={TOKEN_HEADER: address.token},
            json=body.model_dump(mode="json") if body is not None else None,
            timeout=timeout,
        )
        try:
            response = await self._http.send(request, stream=True)
            try:
                content = await _read(response)
            finally:
                await response.aclose()
        except (httpx.HTTPError, httpx.InvalidURL) as error:
            reason = str(error) or type(error).__name__
            raise RemoteUnavailableError(f"{method} {path}: {reason}") from None
        if response.status_code >= 500:
            raise RemoteUnavailableError(
                f"{method} {path} answered {response.status_code}"
            )
        return response.status_code, content


async def _read(response: httpx.Response) -> bytes:
    content = bytearray()
    async for chunk in response.aiter_bytes():
        content += chunk
        if len(content) > MAX_RESULT_BYTES:
            raise RemoteInvalidError(f"an answer over {MAX_RESULT_BYTES} bytes")
    return bytes(content)


def _parse[ModelT: BaseModel](model: type[ModelT], body: bytes) -> ModelT:
    try:
        data: Any = json.loads(body)
        return model.model_validate(data)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise RemoteInvalidError(f"{where}: {first['msg']}") from None
    except ValueError:
        raise RemoteInvalidError("not a JSON document") from None
