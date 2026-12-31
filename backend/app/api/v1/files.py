"""The door of the file manager (compose profile ``files``).

``POST /tma/files/ticket`` gives an administrator a link for a browser;
``/files-open/<ticket>`` of the gateway ends in :func:`open_file_manager`,
which sets the cookie; the gateway asks :func:`check_session` before it lets
any request through to the file manager.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from fastapi.responses import RedirectResponse

from app.api.deps import verify_tma_admin
from app.api.inbox_schemas import FileManagerLink
from app.config import get_settings
from app.core.problems import Problem, ProblemError
from app.core.tma_auth import TmaUser
from app.inbox.file_manager import SESSION_SECONDS, FileManagerAccess

router = APIRouter(tags=["library"])

COOKIE = "ownify_files"
USER_HEADER = "X-Files-User"
# the page of the Mini App that gives a new link; outside of Telegram the
# Mini App says in the reader's language where to open it
_NEW_LINK = "/library/import"


def get_access(request: Request) -> FileManagerAccess:
    """The wired access to the file manager; ``503`` when it does not run."""
    access = getattr(request.app.state, "file_manager_access", None)
    if access is None or not get_settings().files_enabled:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            Problem.NOT_READY,
            "The file manager does not run (COMPOSE_PROFILES)",
        )
    return access


@router.post("/tma/files/ticket", response_model=FileManagerLink)
async def create_ticket(
    user: TmaUser = Depends(verify_tma_admin),
    access: FileManagerAccess = Depends(get_access),
) -> FileManagerLink:
    """A link that opens the file manager once, within two minutes."""
    return FileManagerLink(path=f"/files-open/{access.issue(user.id)}")


@router.get("/files/open/{ticket}", include_in_schema=False)
async def open_file_manager(
    ticket: str, access: FileManagerAccess = Depends(get_access)
) -> Response:
    """Trade a ticket for the cookie and go on to the files."""
    cookie = access.redeem(ticket)
    if cookie is None:
        return RedirectResponse(_NEW_LINK, status.HTTP_303_SEE_OTHER)
    response = RedirectResponse("/files/", status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        COOKIE,
        cookie,
        max_age=SESSION_SECONDS,
        path="/files",
        secure=True,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/files/session", include_in_schema=False)
async def check_session(
    cookie: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    access: FileManagerAccess = Depends(get_access),
) -> Response:
    """For the gateway: whose request this is; ``401`` for everybody else."""
    user = access.user_of(cookie)
    if user is None:
        return Response(status_code=status.HTTP_401_UNAUTHORIZED)
    return Response(
        status_code=status.HTTP_204_NO_CONTENT, headers={USER_HEADER: str(user)}
    )
