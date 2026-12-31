"""Refusals and failures as stable codes.

Every refusal a user can meet carries a machine-readable ``code`` next to the
English ``detail``: the clients show the text of the code in the user's
language, ``detail`` is for logs and API clients. The same codes explain a
failed request (``requests.error_code``) and a locked setting.

The core's codes are :class:`Problem`; an extension declares its own with
``ExtensionRegistry.add_problem_codes``. ``python -m app.contracts`` writes
them to ``contracts/problems.json``, against which the texts are checked.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.errors import RateLimitExceededError


class Problem(StrEnum):
    """The codes of the core."""

    AUTH_INVALID = "auth_invalid"
    USER_NOT_ALLOWED = "user_not_allowed"
    NOT_OWNER = "not_owner"
    ADMIN_ONLY = "admin_only"
    # a link for a new person: unknown, used, expired or revoked
    INVITATION_INVALID = "invitation_invalid"
    # signing a device in: the code is wrong, used or too old; the person has
    # too many; the cookie would travel in the open; only Telegram may ask
    CODE_INVALID = "code_invalid"
    TOO_MANY_DEVICES = "too_many_devices"
    INSECURE_ADDRESS = "insecure_address"
    TELEGRAM_ONLY = "telegram_only"
    DEVICE_NOT_FOUND = "device_not_found"
    # another site made the browser send this
    FOREIGN_PAGE = "foreign_page"
    # a shared link leads to nothing
    NOTHING_SHARED = "nothing_shared"
    USER_NOT_FOUND = "user_not_found"
    # a person whom .env names
    NOT_REMOVABLE = "not_removable"
    REQUEST_NOT_FOUND = "request_not_found"
    TRACK_NOT_FOUND = "track_not_found"
    LYRICS_NOT_FOUND = "lyrics_not_found"
    # correcting a line: the file is another one, a run is on, the text is
    # wrong, the disk says no
    LYRICS_CHANGED = "lyrics_changed"
    LYRICS_BUSY = "lyrics_busy"
    INVALID_LINE = "invalid_line"
    LYRICS_NOT_WRITTEN = "lyrics_not_written"
    # a new search would replace what a user corrected
    LYRICS_EDITED = "lyrics_edited"
    INVALID_TERM = "invalid_term"
    GLOSSARY_FULL = "glossary_full"
    TERM_NOT_FOUND = "term_not_found"
    LIBRARY_ITEM_NOT_FOUND = "library_item_not_found"
    ARTIST_NOT_FOUND = "artist_not_found"
    INVALID_REQUEST = "invalid_request"
    INVALID_SETTING = "invalid_setting"
    ALREADY_RUNNING = "already_running"
    WRONG_STATE = "wrong_state"
    NOT_RETRYABLE = "not_retryable"
    # trimming: too little would stay or nothing go; the track is another one
    # by now; the file cannot be read or cut
    INVALID_RANGE = "invalid_range"
    TRACK_CHANGED = "track_changed"
    TRIM_FAILED = "trim_failed"
    # deleting: a request still works on the files, or no row knows them
    ALBUM_BUSY = "album_busy"
    NOT_REGISTERED = "not_registered"
    NO_TRACKS = "no_tracks"
    CLEANUP_RUNNING = "cleanup_running"
    UP_TO_DATE = "up_to_date"
    TRANSLATION_DISABLED = "translation_disabled"
    WEEKLY_ALBUM_DISABLED = "weekly_album_disabled"
    RATE_LIMITED = "rate_limited"
    # a person's limits: requests of the day, at once, translation of the day
    DAILY_LIMIT = "daily_limit"
    ACTIVE_LIMIT = "active_limit"
    TRANSLATION_LIMIT = "translation_limit"
    # the budget of the whole server is spent for today
    TRANSLATION_PAUSED = "translation_paused"
    NAVIDROME_UNAVAILABLE = "navidrome_unavailable"
    NOT_READY = "not_ready"
    # a module's container: does not answer, says no, stopped reporting, broke
    EXTENSION_UNAVAILABLE = "extension_unavailable"
    EXTENSION_REFUSED = "extension_refused"
    EXTENSION_TIMEOUT = "extension_timeout"
    EXTENSION_FAILED = "extension_failed"
    # a container asked for what its manifest does not name
    EXTENSION_NOT_PERMITTED = "extension_not_permitted"
    LLM_UNAVAILABLE = "llm_unavailable"
    LLM_LIMIT_REACHED = "llm_limit_reached"
    # what the checks find (app/checks)
    NO_ANSWER = "no_answer"
    DATABASE_NOT_WRITABLE = "database_not_writable"
    NAVIDROME_NO_LOGIN = "navidrome_no_login"
    NAVIDROME_LOGIN_REJECTED = "navidrome_login_rejected"
    LLM_NO_KEY = "llm_no_key"
    LLM_KEY_REJECTED = "llm_key_rejected"
    LLM_NO_ANSWER = "llm_no_answer"
    BUDGET_WITHOUT_PRICES = "budget_without_prices"
    LYRICS_NO_ANSWER = "lyrics_no_answer"
    DISK_LOW = "disk_low"
    BACKUP_MISSING = "backup_missing"
    BACKUP_UNREADABLE = "backup_unreadable"
    OFFSITE_NO_ANSWER = "offsite_no_answer"
    OFFSITE_FAILED = "offsite_failed"
    # a request that ended with an error nobody foresaw
    UNEXPECTED = "unexpected"


# The params a code comes with; a code that is not here has none.
PROBLEM_PARAMS: dict[str, tuple[str, ...]] = {
    # lyrics | audio | scan | request | import
    Problem.ALREADY_RUNNING: ("what",),
    Problem.WRONG_STATE: ("status",),
    Problem.RATE_LIMITED: ("seconds",),
    Problem.DAILY_LIMIT: ("limit",),
    Problem.ACTIVE_LIMIT: ("limit",),
}


def core_problem_codes() -> dict[str, tuple[str, ...]]:
    """Every code of the core with the names of its params."""
    return {str(code): PROBLEM_PARAMS.get(code, ()) for code in Problem}


class ProblemError(HTTPException):
    """An HTTP refusal with a code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.code = str(code)
        self.params = dict(params or {})


def problem_body(
    detail: Any, code: str, params: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """The body of a refusal; ``params`` is left out when empty."""
    body: dict[str, Any] = {"detail": detail, "code": str(code)}
    if params:
        body["params"] = dict(params)
    return body


def navidrome_unavailable() -> ProblemError:
    """``502``: the library server does not answer, or not with its data."""
    return ProblemError(
        status.HTTP_502_BAD_GATEWAY,
        Problem.NAVIDROME_UNAVAILABLE,
        "Navidrome is unavailable",
    )


def rate_limit_problem(error: RateLimitExceededError) -> ProblemError:
    """``429`` with the seconds to wait, also as ``Retry-After``."""
    return ProblemError(
        status.HTTP_429_TOO_MANY_REQUESTS,
        Problem.RATE_LIMITED,
        error.message,
        params={"seconds": error.retry_after_seconds},
        headers={"Retry-After": str(error.retry_after_seconds)},
    )


def _response(problem: ProblemError) -> JSONResponse:
    return JSONResponse(
        status_code=problem.status_code,
        content=problem_body(problem.detail, problem.code, problem.params),
        headers=problem.headers,
    )


def register_problem_handlers(app: FastAPI) -> None:
    """Answer every refusal of ``app`` with its code."""

    @app.exception_handler(ProblemError)
    async def _problem(_request: Request, error: ProblemError) -> JSONResponse:
        return _response(error)

    @app.exception_handler(RateLimitExceededError)
    async def _rate_limit(
        _request: Request, error: RateLimitExceededError
    ) -> JSONResponse:
        return _response(rate_limit_problem(error))

    @app.exception_handler(RequestValidationError)
    async def _validation(
        _request: Request, error: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=problem_body(
                jsonable_encoder(error.errors()), Problem.INVALID_REQUEST
            ),
        )
