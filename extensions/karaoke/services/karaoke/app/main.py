"""The container of karaoke: the times of words, and songs without the voice.

It speaks the extension protocol of the backend, which draws its buttons and
gives it the lyrics and the files of tracks. It keeps nothing but its two
models.
"""

from __future__ import annotations

import hmac
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from app.config import Settings
from app.core_client import TOKEN_HEADER, CoreClient
from app.jobs import BadCallError, JobRunner
from app.manifest import ACTIONS, manifest
from app.models import ModelStore
from app.texts import text

logger = logging.getLogger(__name__)

# the rest of the server goes first
_NICENESS = 10


class ActionCall(BaseModel):
    """What the backend sends with an action."""

    job_id: str
    locale: str = "en"
    settings: dict[str, Any] = Field(default_factory=dict)
    target: dict[str, Any] | None = None
    params: dict[str, Any] = Field(default_factory=dict)


def verify_token(
    request: Request, token: str | None = Header(default=None, alias=TOKEN_HEADER)
) -> None:
    """``401`` unless the caller is the backend."""
    expected: str = request.app.state.settings.token
    if not expected or not hmac.compare_digest(
        (token or "").encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail=f"missing or wrong {TOKEN_HEADER}")


def create_app(
    settings: Settings | None = None,
    http: httpx.AsyncClient | None = None,
    web: httpx.Client | None = None,
) -> FastAPI:
    """The app; tests pass the clients that answer instead of the network."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if not settings.token:
            logger.warning(
                "EXTENSION_KARAOKE_TOKEN is empty: every call but /health is refused"
            )
        client = http or httpx.AsyncClient()
        models = web or httpx.Client(timeout=60.0)
        app.state.jobs = JobRunner(
            CoreClient(client, settings.core_url, settings.token),
            ModelStore(settings.models_dir, models, settings.models_url),
            settings.processors(),
        )
        try:
            yield
        finally:
            await app.state.jobs.stop()
            await client.aclose()
            models.close()

    app = FastAPI(title="Ownify Karaoke", version="1", lifespan=lifespan)
    app.state.settings = settings

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/manifest", dependencies=[Depends(verify_token)])
    async def describe() -> dict[str, Any]:
        return manifest()

    @app.post("/actions/{action}", dependencies=[Depends(verify_token)])
    async def start(action: str, call: ActionCall) -> Response:
        """Accept a job; its reports go to the backend."""
        if action not in ACTIONS:
            return _refusal(400, "")
        try:
            app.state.jobs.start(action, call.model_dump())
        except BadCallError as error:
            logger.warning("%s refused: %s", action, error)
            return _refusal(409, text("no-files", call.locale))
        return Response(status_code=202)

    return app


def _refusal(status: int, message: str) -> Response:
    return JSONResponse({"message": message}, status_code=status)


def app() -> FastAPI:
    """The app as uvicorn starts it."""
    settings = Settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
    # it would write the paths of every track
    logging.getLogger("httpx").setLevel(logging.WARNING)
    os.nice(_NICENESS)
    return create_app(settings)
