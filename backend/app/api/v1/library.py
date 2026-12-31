"""The library as a whole: its statistics, and registration on demand.

The bot's ``/scan`` and the Mini App button start one scan of the library (:class:`~app.library.scanner.LibraryScanner`)
and answer at once. The bot's scan reports in the chat (the
``library_scan_completed`` notification); the Mini App's sends nothing to
the chat and reads its result from ``GET /tma/library/scan``. A second call
while a scan runs is a ``409``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.deps import (
    get_library_scanner,
    get_library_statistics,
    get_task_manager,
    verify_internal_token,
    verify_tma_user,
)
from app.api.library_schemas import (
    LibraryScanFolder,
    LibraryScanRequest,
    LibraryScanResponse,
    LibraryScanResult,
    LibraryScanStatus,
    LibraryStatsResponse,
)
from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.library.scanner import SUMMARY_FOLDERS, LibraryScanner
from app.library.statistics import LibraryStatistics

router = APIRouter(tags=["library"])

SCAN_RUNNING = "A library scan is already running"


@router.post(
    "/library/scan",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=LibraryScanResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def scan_library(
    body: LibraryScanRequest,
    scanner: LibraryScanner = Depends(get_library_scanner),
    task_manager: TaskManager | None = Depends(get_task_manager),
) -> LibraryScanResponse:
    """Start a library scan for the acting user (bot ``/scan``)."""
    return await _start(scanner, task_manager, body.telegram_user_id)


@router.post(
    "/tma/library/scan",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=LibraryScanResponse,
)
async def scan_library_tma(
    user: TmaUser = Depends(verify_tma_user),
    scanner: LibraryScanner = Depends(get_library_scanner),
    task_manager: TaskManager | None = Depends(get_task_manager),
) -> LibraryScanResponse:
    """Start a library scan for the Mini App user (no message in the chat)."""
    return await _start(scanner, task_manager, user.id, notify=False)


@router.get("/tma/library/scan", response_model=LibraryScanStatus)
async def scan_status_tma(
    _user: TmaUser = Depends(verify_tma_user),
    scanner: LibraryScanner = Depends(get_library_scanner),
) -> LibraryScanStatus:
    """Whether a scan runs, and what the latest finished one did."""
    report = scanner.last_report
    last = (
        LibraryScanResult(
            registered=len(report.registered),
            settling=report.settling,
            albums=[
                LibraryScanFolder(
                    artist_name=item.artist_name, album_name=item.album_name
                )
                for item in report.registered[:SUMMARY_FOLDERS]
            ],
            finished_at=report.finished_at,
        )
        if report is not None
        else None
    )
    return LibraryScanStatus(running=scanner.running, last=last)


@router.get(
    "/stats",
    response_model=LibraryStatsResponse,
    dependencies=[Depends(verify_internal_token)],
)
async def library_stats(
    statistics: LibraryStatistics = Depends(get_library_statistics),
) -> LibraryStatsResponse:
    """The library in numbers (bot ``/stats``)."""
    return LibraryStatsResponse(**await statistics.read())


@router.get("/tma/stats", response_model=LibraryStatsResponse)
async def library_stats_tma(
    _user: TmaUser = Depends(verify_tma_user),
    statistics: LibraryStatistics = Depends(get_library_statistics),
) -> LibraryStatsResponse:
    """The library in numbers (Mini App home page)."""
    return LibraryStatsResponse(**await statistics.read())


async def _start(
    scanner: LibraryScanner,
    task_manager: TaskManager | None,
    telegram_user_id: int,
    *,
    notify: bool = True,
) -> LibraryScanResponse:
    if task_manager is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "Task manager is not ready",
        )
    if not await scanner.start(telegram_user_id, task_manager, notify=notify):
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.ALREADY_RUNNING,
            SCAN_RUNNING,
            params={"what": "scan"},
        )
    return LibraryScanResponse()
