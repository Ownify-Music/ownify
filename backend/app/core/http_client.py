"""The HTTP client the services share; each call of it is an event."""

from __future__ import annotations

import time
from typing import Any

import httpx

from app.core.journal import record


class JournaledClient(httpx.AsyncClient):
    """Records host, path, answer and duration.

    The query is left out: some services take their keys there.
    """

    async def send(self, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        started = time.monotonic()
        result: dict[str, Any] = {}
        try:
            response = await super().send(request, **kwargs)
            result["status"] = response.status_code
            return response
        except httpx.HTTPError as error:
            result["error"] = type(error).__name__
            raise
        finally:
            record(
                "http_call",
                service=request.url.host,
                method=request.method,
                path=request.url.path,
                duration_ms=round((time.monotonic() - started) * 1000),
                **result,
            )
