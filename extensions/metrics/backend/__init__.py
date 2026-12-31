"""Numbers of the server for Prometheus: ``GET /api/v1/metrics``."""

from __future__ import annotations

import hmac
import logging
from typing import Any

from fastapi import APIRouter, Header, Request, Response, status
from prometheus_client import CONTENT_TYPE_LATEST

from app.core.journal import add_reader
from app.core.problems import Problem, ProblemError
from app.db.base import engine
from app.extensions.metrics.meters import Meters, time_queries
from app.extensions.metrics.settings import MetricsSettings
from app.extensions.registry import ExtensionRegistry

logger = logging.getLogger(__name__)

router = APIRouter(tags=["metrics"])


async def start(state: Any) -> None:
    settings: MetricsSettings = state.extensions.settings(MetricsSettings)
    if not settings.metrics_token:
        logger.warning("METRICS_TOKEN is empty: nobody gets the metrics")
    meters = Meters(state)
    state.meters = meters
    stop_timing = time_queries(engine.sync_engine, meters.queries)
    stop_reading = add_reader(meters.read)
    state.stop_meters = [stop_timing, stop_reading]


async def stop(state: Any) -> None:
    for undo in getattr(state, "stop_meters", ()):
        undo()


@router.get("/metrics", include_in_schema=False)
async def metrics(
    request: Request, authorization: str | None = Header(default=None)
) -> Response:
    """All numbers in the text format of Prometheus."""
    state = request.app.state
    token = state.extensions.settings(MetricsSettings).metrics_token
    given = (authorization or "").encode()
    if not token or not hmac.compare_digest(given, f"Bearer {token}".encode()):
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            "The metrics need their token",
        )
    return Response(await state.meters.text(), media_type=CONTENT_TYPE_LATEST)


def register(registry: ExtensionRegistry) -> None:
    registry.add_settings(MetricsSettings)
    registry.add_router(router, prefix="/api/v1")
    registry.add_startup(start)
    registry.add_shutdown(stop)
