"""The container of Radar: tracks worth hearing that the library does not have.

It speaks the extension protocol of the backend, which draws its settings and
buttons and lends it the language model and the library. It keeps nothing: no
database, no files.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from app.catalogs import (
    Catalog,
    CatalogError,
    DeezerCatalog,
    ItunesCatalog,
    preview_address,
)
from app.config import Settings
from app.core_client import TOKEN_HEADER, CoreClient
from app.jobs import BadCallError, JobRunner
from app.manifest import manifest
from app.selection import Selector
from app.texts import text

logger = logging.getLogger(__name__)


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
    settings: Settings | None = None, http: httpx.AsyncClient | None = None
) -> FastAPI:
    """The app; tests pass the client that answers instead of the network."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if not settings.token:
            logger.warning(
                "EXTENSION_DISCOVERY_TOKEN is empty: every call but /health is refused"
            )
        client = http or httpx.AsyncClient()
        core = CoreClient(client, settings.core_url, settings.token)
        catalogs: list[Catalog] = [DeezerCatalog(client), ItunesCatalog(client)]
        app.state.catalogs = catalogs
        app.state.jobs = JobRunner(core, Selector(core, catalogs))
        try:
            yield
        finally:
            await app.state.jobs.stop()
            await client.aclose()

    app = FastAPI(title="Ownify Radar", version="1", lifespan=lifespan)
    app.state.settings = settings

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/manifest", dependencies=[Depends(verify_token)])
    async def describe() -> dict[str, Any]:
        return manifest()

    @app.post("/actions/preview", dependencies=[Depends(verify_token)])
    async def preview(call: ActionCall) -> Response:
        """The address of a preview, at once; no data when there is none."""
        source, track_id = call.params.get("source"), call.params.get("id")
        try:
            url = await preview_address(app.state.catalogs, str(source), str(track_id))
        except CatalogError as error:
            logger.warning("preview: %s", error)
            return _refusal(409, text("catalogs-down", call.locale))
        return JSONResponse({"result": {"data": {"url": url} if url else None}})

    @app.post("/actions/{action}", dependencies=[Depends(verify_token)])
    async def start(action: str, call: ActionCall) -> Response:
        """Accept a selection; its reports go to the backend."""
        if action not in ("pick", "similar"):
            return _refusal(400, "")
        try:
            app.state.jobs.start(action, call.model_dump())
        except BadCallError as error:
            logger.warning("%s refused: %s", action, error)
            return _refusal(400, text("no-names", call.locale))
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
    # it would write the names of every track asked for
    logging.getLogger("httpx").setLevel(logging.WARNING)
    return create_app(settings)
