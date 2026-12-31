"""The time zone of the server (``TZ``)."""

from __future__ import annotations

import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

logger = logging.getLogger(__name__)


def server_zone(name: str) -> ZoneInfo:
    """The time zone ``name``; UTC, with a warning, when there is none."""
    try:
        return ZoneInfo(name.strip() or "UTC")
    except (ZoneInfoNotFoundError, ValueError, OSError):
        logger.warning("TZ=%r is no time zone: using UTC", name)
        return ZoneInfo("UTC")
