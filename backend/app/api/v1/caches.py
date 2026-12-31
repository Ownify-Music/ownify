"""The caches of lyrics and translations: emptied by an administrator."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query

from app.access.people import People
from app.api.deps import (
    ensure_admin,
    get_caches,
    get_people,
    verify_internal_token,
)
from app.api.lyrics_schemas import CacheClearedResponse

router = APIRouter(tags=["caches"])


@router.delete(
    "/caches/{name}",
    response_model=CacheClearedResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def clear_cache(
    name: Literal["lyrics", "translations"],
    telegram_user_id: int = Query(...),
    caches: dict[str, Any] = Depends(get_caches),
    people: People = Depends(get_people),
) -> CacheClearedResponse:
    """Forget what was found or translated (bot ``/clearcache``).

    The caches are shared by all users, so only an administrator may empty them.
    """
    ensure_admin(people, telegram_user_id)
    return CacheClearedResponse(removed=await caches[name].clear())
