"""The setting of the module."""

from __future__ import annotations

from pydantic import Field

from app.config import Settings


class MetricsSettings(Settings):
    """The core settings plus the token of the metrics."""

    # what Prometheus signs in with; empty = nobody gets them
    metrics_token: str = Field(default="", alias="METRICS_TOKEN")
