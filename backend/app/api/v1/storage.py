"""The space on the disk: what takes it, and the clean-up."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.access.people import People
from app.api.deps import (
    get_people,
    get_storage,
    verify_tma_admin,
    verify_tma_user,
)
from app.api.library_schemas import CleanUpResponse, StorageResponse
from app.config import get_settings
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.library.storage import CleanUpRunningError, Storage

router = APIRouter(tags=["tma"])


@router.get("/tma/storage", response_model=StorageResponse)
async def read_storage(
    user: TmaUser = Depends(verify_tma_user),
    storage: Storage = Depends(get_storage),
    people: People = Depends(get_people),
) -> StorageResponse:
    """Free space and the areas; the sizes may be ten minutes old."""
    settings = get_settings()
    disk = storage.disk()
    return StorageResponse(
        total_bytes=disk.total if disk else None,
        free_bytes=disk.free if disk else None,
        low=storage.is_low(),
        warn_below_bytes=storage.warn_below,
        scan_interval_hours=settings.library_scan_interval_hours,
        areas=await storage.areas(),
        can_clean_up=people.is_admin(user.id),
    )


@router.post("/tma/storage/cleanup", response_model=CleanUpResponse)
async def clean_up_storage(
    _user: TmaUser = Depends(verify_tma_admin),
    storage: Storage = Depends(get_storage),
) -> CleanUpResponse:
    """Remove temporary files and the leftovers of interrupted work."""
    try:
        return CleanUpResponse(freed_bytes=await storage.clean_up())
    except CleanUpRunningError:
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.CLEANUP_RUNNING,
            "A clean-up is already running",
        ) from None
