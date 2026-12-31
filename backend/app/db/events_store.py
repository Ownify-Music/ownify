"""Processed webhook events: deduplication fingerprints.

Part of the repository (:mod:`app.db.repository` re-exports every public
name).
"""

from __future__ import annotations

import logging

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ProcessedEvent

logger = logging.getLogger(__name__)


async def is_event_processed(session: AsyncSession, event_id: str) -> bool:
    """Return whether a webhook event has already been handled."""
    stmt = select(ProcessedEvent.id).where(ProcessedEvent.id == event_id)
    return (await session.execute(stmt)).scalar_one_or_none() is not None


async def prune_processed_events(session: AsyncSession, older_than: str) -> int:
    """Delete webhook fingerprints received before ``older_than``.

    ``older_than`` is an ISO 8601 UTC timestamp in the same format as
    ``ProcessedEvent.received_at``, so the string comparison is chronological.
    Returns the number of deleted rows.
    """
    stmt = delete(ProcessedEvent).where(ProcessedEvent.received_at < older_than)
    result = await session.execute(stmt)
    await session.commit()
    return int(result.rowcount or 0)


async def mark_event_processed(
    session: AsyncSession,
    event_id: str,
    event_type: str,
) -> ProcessedEvent:
    """Record a webhook event as handled for deduplication."""
    event = ProcessedEvent(id=event_id, event_type=event_type)
    session.add(event)
    await session.commit()
    return event
