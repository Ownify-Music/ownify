"""Rows of ``server_users`` and ``invitations``.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Invitation, ServerUser, _utc_now


async def list_server_users(session: AsyncSession) -> list[ServerUser]:
    """Everybody the server has met."""
    return list((await session.execute(select(ServerUser))).scalars())


async def save_server_user(
    session: AsyncSession, telegram_user_id: int, values: Mapping[str, Any]
) -> ServerUser:
    """Write the given columns of a person, who is created if new, and commit."""
    row = await session.merge(
        ServerUser(
            telegram_user_id=telegram_user_id, **{**values, "updated_at": _utc_now()}
        )
    )
    await session.commit()
    await session.refresh(row)
    session.expunge(row)
    return row


async def create_invitation(
    session: AsyncSession, token_hash: str, created_by: int, expires_at: str
) -> Invitation:
    row = Invitation(
        token_hash=token_hash, created_by=created_by, expires_at=expires_at
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def list_open_invitations(session: AsyncSession, now: str) -> list[Invitation]:
    """Not used, not revoked, not expired; newest first."""
    rows = await session.execute(
        select(Invitation).where(*_open(now)).order_by(Invitation.id.desc())
    )
    return list(rows.scalars())


async def revoke_invitation(
    session: AsyncSession, invitation_id: int, now: str
) -> bool:
    """Whether there was an open invitation to revoke."""
    result = await session.execute(
        update(Invitation)
        .where(Invitation.id == invitation_id, *_open(now))
        .values(revoked_at=now)
    )
    await session.commit()
    return result.rowcount > 0


async def use_invitation(
    session: AsyncSession, token_hash: str, used_by: int, now: str
) -> int | None:
    """Use an open invitation up; who made it, or ``None``.

    One conditional update: two people cannot share a link.
    """
    result = await session.execute(
        update(Invitation)
        .where(Invitation.token_hash == token_hash, *_open(now))
        .values(used_by=used_by, used_at=now)
    )
    await session.commit()
    if not result.rowcount:
        return None
    return await session.scalar(
        select(Invitation.created_by).where(Invitation.token_hash == token_hash)
    )


def _open(now: str) -> tuple[Any, ...]:
    return (
        Invitation.used_at.is_(None),
        Invitation.revoked_at.is_(None),
        Invitation.expires_at > now,
    )
