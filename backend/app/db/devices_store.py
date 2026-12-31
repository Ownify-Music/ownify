"""Rows of ``devices`` and ``device_codes``.

Part of the database layer next to :mod:`app.db.repository`, which re-exports
these functions, so callers keep using ``repository.<name>``. Every function
that writes commits.
"""

from __future__ import annotations

from sqlalchemy import CursorResult, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Device, DeviceCode


async def replace_device_code(
    session: AsyncSession,
    code_hash: str,
    telegram_user_id: int,
    expires_at: str,
    now: str,
) -> None:
    """Keep one code of a person: the newest."""
    await session.execute(
        delete(DeviceCode).where(
            or_(
                DeviceCode.telegram_user_id == telegram_user_id,
                DeviceCode.expires_at <= now,
            )
        )
    )
    session.add(
        DeviceCode(
            code_hash=code_hash,
            telegram_user_id=telegram_user_id,
            expires_at=expires_at,
        )
    )
    await session.commit()


async def owner_of_device_code(
    session: AsyncSession, code_hash: str, now: str
) -> int | None:
    """Whose code this is, while it holds."""
    return await session.scalar(
        select(DeviceCode.telegram_user_id).where(
            DeviceCode.code_hash == code_hash, DeviceCode.expires_at > now
        )
    )


async def trade_device_code(
    session: AsyncSession, code_hash: str, device: Device
) -> bool:
    """Use the code up for ``device``; ``False`` when another one was faster."""
    used: CursorResult = await session.execute(
        delete(DeviceCode).where(DeviceCode.code_hash == code_hash)
    )
    if not used.rowcount:
        await session.rollback()
        return False
    session.add(device)
    await session.commit()
    return True


async def device_of_token(session: AsyncSession, token_hash: str) -> Device | None:
    return await session.scalar(select(Device).where(Device.token_hash == token_hash))


async def list_devices(session: AsyncSession, telegram_user_id: int) -> list[Device]:
    """The person's devices, the last used first."""
    rows = await session.scalars(
        select(Device)
        .where(Device.telegram_user_id == telegram_user_id)
        .order_by(Device.last_seen_at.desc(), Device.id)
    )
    return list(rows)


async def count_devices(session: AsyncSession, telegram_user_id: int) -> int:
    count = await session.scalar(
        select(func.count()).where(Device.telegram_user_id == telegram_user_id)
    )
    return count or 0


async def touch_device(
    session: AsyncSession, device_id: str, now: str, address: str | None
) -> None:
    """Note that a device was used."""
    await session.execute(
        update(Device)
        .where(Device.id == device_id)
        .values(last_seen_at=now, last_address=address)
    )
    await session.commit()


async def delete_device(
    session: AsyncSession, device_id: str, telegram_user_id: int
) -> bool:
    """Whether this person had such a device."""
    gone: CursorResult = await session.execute(
        delete(Device).where(
            Device.id == device_id, Device.telegram_user_id == telegram_user_id
        )
    )
    await session.commit()
    return gone.rowcount > 0


async def delete_idle_devices(session: AsyncSession, unused_since: str) -> None:
    """Forget the devices nobody used after this moment."""
    await session.execute(delete(Device).where(Device.last_seen_at < unused_since))
    await session.commit()


async def delete_devices_of(session: AsyncSession, telegram_user_id: int) -> None:
    """Every device of a person, and the code for the next one."""
    for table in (Device, DeviceCode):
        await session.execute(
            delete(table).where(table.telegram_user_id == telegram_user_id)
        )
    await session.commit()
