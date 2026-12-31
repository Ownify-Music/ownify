"""Liveness endpoint with downstream reachability probes (no authentication)."""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Depends, Request

from app.api.deps import get_http_client
from app.config import Settings, get_settings
from app.extensions.runtime import extension_health

logger = logging.getLogger(__name__)

router = APIRouter()

_PROBE_TIMEOUT = 5.0


async def probe(http_client: httpx.AsyncClient, url: str) -> bool:
    """Return whether ``url`` answers with a non-5xx status.

    A connection failure, timeout, or server error marks the dependency as
    unreachable; any other response (including 401/404) proves the service is
    up, so the probe never requires credentials.
    """
    try:
        response = await http_client.get(url, timeout=_PROBE_TIMEOUT)
    except httpx.HTTPError as error:
        logger.warning("health probe failed for %s: %s", url, error)
        return False
    return response.status_code < 500


@router.get("/health", tags=["health"])
async def health(
    request: Request,
    http_client: httpx.AsyncClient = Depends(get_http_client),
    settings: Settings = Depends(get_settings),
) -> dict[str, bool | str]:
    """Return service liveness plus reachability flags of the dependencies.

    Extensions add their own components as ``<name>_reachable``; so does every
    container that describes itself.
    """
    navidrome_reachable = await probe(http_client, f"{settings.navidrome_url}/ping")
    result: dict[str, bool | str] = {
        "status": "ok",
        "navidrome_reachable": navidrome_reachable,
    }
    extensions = getattr(request.app.state, "extensions", None)
    if extensions is not None:
        checks = await extension_health(extensions, request.app.state)
        for name, reachable in checks.items():
            result[f"{name}_reachable"] = reachable
    remote = getattr(request.app.state, "remote_directory", None)
    if remote is not None:
        for name, reachable in remote.reachability().items():
            result[f"{name}_reachable"] = reachable
    return result
