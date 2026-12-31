"""Import of an own archive into the library, for administrators.

The Mini App imports from the inbox only. The command line
(``python -m app.cli import``) comes with the internal token and may name any
folder the backend can read. Both read the progress of the one import there
is from the same report.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi import APIRouter, Depends, status

from app.api.deps import (
    get_inbox,
    get_task_manager,
    verify_internal_token,
    verify_tma_admin,
)
from app.api.inbox_schemas import (
    InboxImportOptions,
    InboxImportRequest,
    InboxReportView,
    InboxStatus,
)
from app.config import get_settings
from app.core.problems import Problem, ProblemError
from app.core.task_manager import TaskManager
from app.core.tma_auth import TmaUser
from app.inbox.service import BadFolderError, ImportOptions, Inbox
from app.library.scanner import owner_id

router = APIRouter(tags=["library"])

_PATH = "/library/import"
_internal = [Depends(verify_internal_token)]


@router.get(_PATH, response_model=InboxStatus, dependencies=_internal)
async def import_status(inbox: Inbox = Depends(get_inbox)) -> InboxStatus:
    """The import that runs, or the latest one (command line)."""
    return _status(inbox)


@router.post(
    _PATH,
    response_model=InboxStatus,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=_internal,
)
async def start_import(
    body: InboxImportRequest,
    inbox: Inbox = Depends(get_inbox),
    task_manager: TaskManager | None = Depends(get_task_manager),
) -> InboxStatus:
    """Start an import from any folder (command line)."""
    user = body.telegram_user_id or owner_id(get_settings())
    if user is None:
        raise ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            Problem.INVALID_REQUEST,
            "TELEGRAM_ALLOWED_USER_IDS names nobody who could own the albums",
        )
    options = replace(_options(inbox, body), workers=body.workers)
    if body.folder:
        options = replace(options, folder=Path(body.folder))
    return await _start(inbox, task_manager, user, options, notify=body.notify)


@router.delete(_PATH, response_model=InboxStatus, dependencies=_internal)
async def stop_import(inbox: Inbox = Depends(get_inbox)) -> InboxStatus:
    """End the import after the album it works on (command line)."""
    inbox.stop()
    return _status(inbox)


@router.get(
    f"/tma{_PATH}",
    response_model=InboxStatus,
    dependencies=[Depends(verify_tma_admin)],
)
async def import_status_tma(inbox: Inbox = Depends(get_inbox)) -> InboxStatus:
    """The import that runs, or the latest one (Mini App)."""
    return _status(inbox)


@router.post(
    f"/tma{_PATH}", response_model=InboxStatus, status_code=status.HTTP_202_ACCEPTED
)
async def start_import_tma(
    body: InboxImportOptions,
    user: TmaUser = Depends(verify_tma_admin),
    inbox: Inbox = Depends(get_inbox),
    task_manager: TaskManager | None = Depends(get_task_manager),
) -> InboxStatus:
    """Start an import of the inbox (Mini App)."""
    return await _start(inbox, task_manager, user.id, _options(inbox, body))


@router.delete(
    f"/tma{_PATH}",
    response_model=InboxStatus,
    dependencies=[Depends(verify_tma_admin)],
)
async def stop_import_tma(inbox: Inbox = Depends(get_inbox)) -> InboxStatus:
    """End the import after the album it works on (Mini App)."""
    inbox.stop()
    return _status(inbox)


def _options(inbox: Inbox, body: InboxImportOptions) -> ImportOptions:
    default = inbox.defaults()
    return replace(
        default,
        dry_run=body.dry_run,
        strategy=body.strategy or default.strategy,
        translate=default.translate if body.translate is None else body.translate,
        on_conflict=body.on_conflict,
        choices=dict(body.choices),
        again=body.again,
    )


async def _start(
    inbox: Inbox,
    task_manager: TaskManager | None,
    telegram_user_id: int,
    options: ImportOptions,
    *,
    notify: bool = True,
) -> InboxStatus:
    if task_manager is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "Task manager is not ready",
        )
    try:
        report = await inbox.start(
            telegram_user_id, task_manager, options, notify=notify
        )
    except BadFolderError as error:
        raise ProblemError(
            status.HTTP_422_UNPROCESSABLE_CONTENT, Problem.INVALID_REQUEST, str(error)
        ) from error
    if report is None:
        raise ProblemError(
            status.HTTP_409_CONFLICT,
            Problem.ALREADY_RUNNING,
            "An import is already running",
            params={"what": "import"},
        )
    return _status(inbox)


def _status(inbox: Inbox) -> InboxStatus:
    default = inbox.defaults()
    report = inbox.report
    return InboxStatus(
        running=inbox.running,
        folder=str(inbox.folder),
        strategy=default.strategy,
        translate=default.translate,
        recognizes=inbox.recognizes,
        files_enabled=get_settings().files_enabled,
        report=InboxReportView(**report.as_dict()) if report else None,
    )
