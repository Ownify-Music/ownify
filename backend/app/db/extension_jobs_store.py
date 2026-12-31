"""Rows of ``extension_jobs``: what a module's container was asked to do.

Part of the repository (:mod:`app.db.repository` re-exports every public
name); callers pass in an ``AsyncSession``. A job leaves ``running`` once: the
writes are conditional updates, so a late report changes nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ExtensionJob, _utc_now

JOB_RUNNING = "running"
JOB_DONE = "done"
JOB_FAILED = "failed"


async def create_extension_job(session: AsyncSession, **fields: Any) -> ExtensionJob:
    """Store a running job and commit."""
    job = ExtensionJob(**fields)
    session.add(job)
    await session.commit()
    return job


async def get_extension_job(session: AsyncSession, job_id: str) -> ExtensionJob | None:
    """The job as it is in the database now."""
    return await session.get(ExtensionJob, job_id, populate_existing=True)


async def list_extension_jobs(
    session: AsyncSession,
    telegram_user_id: int,
    extension: str,
    action: str,
    *,
    state: str | None = None,
    limit: int | None = None,
) -> list[ExtensionJob]:
    """The user's jobs of an action, newest first."""
    query = (
        select(ExtensionJob)
        .where(
            ExtensionJob.telegram_user_id == telegram_user_id,
            ExtensionJob.extension == extension,
            ExtensionJob.action == action,
        )
        .order_by(ExtensionJob.created_at.desc())
        .limit(limit)
    )
    if state is not None:
        query = query.where(ExtensionJob.state == state)
    return list(await session.scalars(query))


async def update_running_extension_job(
    session: AsyncSession, job_id: str, values: Mapping[str, Any]
) -> bool:
    """Change a job that still runs and commit; ``False`` when it does not."""
    changed = await session.execute(
        update(ExtensionJob)
        .where(ExtensionJob.id == job_id, ExtensionJob.state == JOB_RUNNING)
        .values(**values, updated_at=_utc_now())
    )
    await session.commit()
    return changed.rowcount > 0


async def list_silent_extension_jobs(session: AsyncSession, now: datetime) -> list[str]:
    """The running jobs that have not reported within their time."""
    rows = await session.execute(
        select(
            ExtensionJob.id, ExtensionJob.updated_at, ExtensionJob.timeout_seconds
        ).where(ExtensionJob.state == JOB_RUNNING)
    )
    return [
        job_id
        for job_id, updated_at, seconds in rows
        if _parsed(updated_at) + timedelta(seconds=seconds) < now
    ]


def _parsed(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


async def prune_extension_jobs(session: AsyncSession, keep: int) -> int:
    """Delete finished jobs beyond the newest ``keep`` per user and action."""
    age = (
        func.row_number()
        .over(
            partition_by=(
                ExtensionJob.telegram_user_id,
                ExtensionJob.extension,
                ExtensionJob.action,
            ),
            order_by=ExtensionJob.created_at.desc(),
        )
        .label("age")
    )
    ranked = (
        select(ExtensionJob.id, age).where(ExtensionJob.state != JOB_RUNNING).subquery()
    )
    old = select(ranked.c.id).where(ranked.c.age > keep)
    removed = await session.execute(
        delete(ExtensionJob)
        .where(ExtensionJob.id.in_(old))
        .execution_options(synchronize_session=False)
    )
    await session.commit()
    return removed.rowcount
