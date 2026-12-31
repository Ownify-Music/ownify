"""FastAPI dependencies for the backend API surface."""

from __future__ import annotations

import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import httpx
from fastapi import Depends, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.access.devices import Devices
from app.access.limits import Limits, RequestLimitError
from app.access.people import People
from app.api.sessions import client_address, token_of
from app.artists.profile import ArtistService
from app.artists.similar_tracks import SimilarTracksService
from app.audio.audio_service import AudioService
from app.config import get_settings
from app.core.errors import RateLimitExceededError, TmaAuthError
from app.core.event_stream import EventHub
from app.core.navidrome_client import NavidromeClient
from app.core.problems import Problem, ProblemError, rate_limit_problem
from app.core.rate_limiter import RateLimiter
from app.core.task_manager import TaskManager
from app.core.tma_auth import (
    MOCK_INITDATA_HASH,
    TmaUser,
    parse_user_json,
    validate_init_data,
)
from app.db.base import SessionFactory
from app.db.statuses import CORE_ORDER, active_statuses
from app.extensions.registry import RetryHandler
from app.inbox.service import Inbox
from app.library.deletion import LibraryDeletion
from app.library.lookup import LibraryLookup
from app.library.scanner import LibraryScanner
from app.library.service import LibraryService
from app.library.statistics import LibraryStatistics
from app.library.storage import Storage
from app.library.track_page import TrackPageService
from app.library.weekly_album import WeeklyAlbumService
from app.lyrics.glossary import Glossary
from app.lyrics.lyrics_editor import LyricsEditor
from app.lyrics.lyrics_reader import MIN_PREVIEW_LINES
from app.pipeline.request_pipeline import RequestPipeline
from app.remote.actions import ActionService
from app.remote.client import RemoteClient
from app.remote.directory import RemoteDirectory
from app.remote.settings import RemoteSettings
from app.server_settings.service import ServerSettings
from app.singalong.service import Singalong
from app.trim.service import TrimService
from app.user_settings.service import UserSettingsService

logger = logging.getLogger(__name__)

_DEV_MODE_WARNED = False

# how internal calls name the person they act for
ACTING_USER = "telegram_user_id"
# what a stranger who opens an invitation causes: they accept it, and are
# written to in their language
FOR_STRANGERS = ("/invitations/accept", "/locale")


async def _acting_user(request: Request) -> int | None:
    """Whom an internal call names as the one who acts, wherever it says so."""
    named: Any = request.path_params.get(ACTING_USER) or request.query_params.get(
        ACTING_USER
    )
    kind = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if named is None and kind == "application/json":
        try:
            body = await request.json()
        except ValueError:
            return None  # the route refuses it
        named = body.get(ACTING_USER) if isinstance(body, dict) else None
    try:
        return None if named is None else int(named)
    except (TypeError, ValueError):
        return None  # the route refuses it


async def verify_internal_token(
    request: Request,
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
) -> None:
    """Reject calls without the internal token, or for a person without access.

    Every ``/api/v1/*`` route depends on this guard. The header value is
    compared constant-time against ``Settings.backend_internal_token``. The
    bot remembers for a moment who has access; the person a call acts for is
    therefore asked about here again, so that a removed one is refused at
    once. Only opening an invitation (``FOR_STRANGERS``) is for others.
    """
    expected = get_settings().backend_internal_token
    if (
        not expected
        or x_internal_token is None
        or not hmac.compare_digest(
            x_internal_token.encode("utf-8"), expected.encode("utf-8")
        )
    ):
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED, Problem.AUTH_INVALID, "Invalid internal token"
        )
    if request.url.path.endswith(FOR_STRANGERS):
        return
    user_id = await _acting_user(request)
    if user_id is not None and not get_people(request).allowed(user_id):
        raise ProblemError(
            status.HTTP_403_FORBIDDEN, Problem.USER_NOT_ALLOWED, "User not allowed"
        )


def _warn_dev_mode_once() -> None:
    """Log the dev-mode acceptance WARNING exactly once per process."""
    global _DEV_MODE_WARNED
    if not _DEV_MODE_WARNED:
        logger.warning("TMA dev mode active — mock initData accepted")
        _DEV_MODE_WARNED = True


# Headers only a reverse proxy adds; the gateway always sets both on the
# public TMA route (``gateway/nginx.conf``), overwriting client values.
_PROXY_HEADERS = ("x-ownify-gateway", "x-forwarded-for")


def _came_through_proxy(request: Request) -> bool:
    """Whether the request passed the public gateway (or any reverse proxy)."""
    return any(header in request.headers for header in _PROXY_HEADERS)


def _dev_mode_user(request: Request, pairs: dict[str, list[str]]) -> TmaUser:
    """Accept the SDK mock initData — only for a direct, non-proxied request.

    The mock hash is public, so the dev-mode bypass must never be reachable
    from the Internet. Every request through the gateway carries
    ``X-Ownify-Gateway`` and ``X-Forwarded-For`` (set by nginx, overwriting
    any client value), so such a request gets ``401`` no matter how the hash
    was encoded. Only the local dev loop — a client talking to the backend
    directly — can use the mock.
    """
    if _came_through_proxy(request):
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            "Dev mode mock initData is not allowed through the gateway",
        )
    _warn_dev_mode_once()
    user_json = pairs.get("user", [None])[0]
    if not user_json:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            "Invalid Telegram initData: missing_fields",
        )
    try:
        return parse_user_json(user_json)
    except TmaAuthError:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            "Invalid Telegram initData: bad_user_json",
        ) from None


def get_people(request: Request) -> People:
    """Return the people of the server (those of ``.env`` when not wired)."""
    people = getattr(request.app.state, "people", None)
    return people if people is not None else People(get_settings())


def ensure_admin(people: People, telegram_user_id: int) -> None:
    """``403`` for everybody who does not run the server."""
    if not people.is_admin(telegram_user_id):
        raise ProblemError(
            status.HTTP_403_FORBIDDEN,
            Problem.ADMIN_ONLY,
            "Only an administrator may do this",
        )


async def verify_tma_user(
    request: Request,
    x_telegram_init_data: str | None = Header(
        default=None, alias="X-Telegram-Init-Data"
    ),
) -> TmaUser:
    """Whose call this is: Telegram's word, or the session of a device.

    The first of the ``X-Telegram-Init-Data`` header, ``Authorization`` and the
    session cookie counts; one that is not valid is refused (``401``) whatever
    else the call brings. ``request.state.device_id`` names the device of a
    session. Everybody is asked for access again (``403``).
    """
    request.state.device_id = None
    if x_telegram_init_data is not None:
        user = _user_of_init_data(request, x_telegram_init_data)
    else:
        user = await _user_of_session(request)
    if not get_people(request).allowed(user.id):
        raise ProblemError(
            status.HTTP_403_FORBIDDEN, Problem.USER_NOT_ALLOWED, "User not allowed"
        )
    return user


def _user_of_init_data(request: Request, init_data: str) -> TmaUser:
    """HMAC-SHA256 signature (or the mock hash of the dev mode), then its age."""
    settings = get_settings()
    pairs = parse_qs(init_data, keep_blank_values=True)
    if settings.tma_dev_mode and pairs.get("hash", [None])[0] == MOCK_INITDATA_HASH:
        return _dev_mode_user(request, pairs)
    try:
        return validate_init_data(
            init_data,
            settings.telegram_bot_token,
            settings.tma_initdata_max_age_seconds,
        )
    except TmaAuthError as error:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED,
            Problem.AUTH_INVALID,
            f"Invalid Telegram initData: {error.message}",
        ) from None


async def _user_of_session(request: Request) -> TmaUser:
    """The person a device was signed in for, named as Telegram last did."""
    token = token_of(request)
    if token is None:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED, Problem.AUTH_INVALID, "Not signed in"
        )
    session = await get_devices(request).session_of(token, client_address(request))
    if session is None:
        raise ProblemError(
            status.HTTP_401_UNAUTHORIZED, Problem.AUTH_INVALID, "The session has ended"
        )
    request.state.device_id = session.device_id
    people = get_people(request)
    if not people.allowed(session.telegram_user_id):
        return TmaUser(id=session.telegram_user_id, first_name="")
    person = people.person(session.telegram_user_id)
    return TmaUser(
        id=person.telegram_user_id,
        first_name=person.name or person.username or "",
        username=person.username,
    )


async def verify_telegram_user(
    request: Request, user: TmaUser = Depends(verify_tma_user)
) -> TmaUser:
    """The validated user, who must be in Telegram now."""
    if request.state.device_id is not None:
        raise ProblemError(
            status.HTTP_403_FORBIDDEN,
            Problem.TELEGRAM_ONLY,
            "Only possible in Telegram",
        )
    return user


async def verify_tma_admin(
    user: TmaUser = Depends(verify_tma_user), people: People = Depends(get_people)
) -> TmaUser:
    """The validated user, who must be an administrator."""
    ensure_admin(people, user.id)
    return user


def _wired(request: Request, name: str) -> Any:
    """What ``lifespan`` has stored on ``app.state`` under ``name``."""
    service = getattr(request.app.state, name, None)
    if service is None:
        raise RuntimeError(f"{name} is not wired into app.state")
    return service


def _ready(request: Request, name: str, refusal: str) -> Any:
    """Like :func:`_wired`, but its absence is an answer: ``503``."""
    service = getattr(request.app.state, name, None)
    if service is None:
        raise ProblemError(
            status.HTTP_503_SERVICE_UNAVAILABLE, Problem.NOT_READY, refusal
        )
    return service


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    """Return the async session factory wired into ``app.state``.

    Falls back to the module-level factory so the app remains usable when the
    lifespan hook did not run (e.g. in isolated contract tests).
    """
    factory = getattr(request.app.state, "session_factory", None)
    return factory if factory is not None else SessionFactory


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Return the single shared HTTP client created by ``lifespan``."""
    return _wired(request, "http_client")


def get_task_manager(request: Request) -> TaskManager | None:
    """Return the shared TaskManager, or ``None`` when not wired yet."""
    return getattr(request.app.state, "task_manager", None)


def get_request_pipeline(request: Request) -> RequestPipeline | None:
    """Return the wired request pipeline, or ``None`` when not wired yet."""
    return getattr(request.app.state, "request_pipeline", None)


def get_devices(request: Request) -> Devices:
    """Return the devices signed in outside Telegram (503 when not wired)."""
    return _ready(request, "devices", "Devices are not ready")


def get_event_hub(request: Request) -> EventHub:
    """Return the open event streams (503 when not wired)."""
    return _ready(request, "event_hub", "Events are not ready")


def get_action_service(request: Request) -> ActionService:
    """Return the service of the containers' actions (503 when not wired)."""
    return _ready(request, "remote_actions", "Extension actions are not ready")


def get_remote_directory(request: Request) -> RemoteDirectory:
    """Return the directory of the modules' containers (empty when not wired)."""
    directory = getattr(request.app.state, "remote_directory", None)
    if directory is None:
        directory = RemoteDirectory(RemoteClient(get_http_client(request)), [])
    return directory


def get_remote_settings(request: Request) -> RemoteSettings:
    """Return the users' settings of the containers."""
    return RemoteSettings(get_session_factory(request))


def get_library_lookup(request: Request) -> LibraryLookup:
    """Return the shared lookup of tracks in the library."""
    lookup = getattr(request.app.state, "library_lookup", None)
    if lookup is None:
        lookup = LibraryLookup(get_navidrome_client(request))
        request.app.state.library_lookup = lookup
    return lookup


def get_inbox(request: Request) -> Inbox:
    """Return the wired import of own files (503 when it is not wired)."""
    return _ready(request, "inbox", "The import is not ready")


def get_library_scanner(request: Request) -> LibraryScanner:
    """Return the wired library scanner (503 when it is not wired)."""
    return _ready(request, "library_scanner", "Library scanner is not ready")


def get_active_statuses(request: Request) -> tuple[str, ...]:
    """The non-terminal request statuses of this application, in order."""
    order = getattr(request.app.state, "request_statuses", CORE_ORDER)
    return active_statuses(order)


def get_waiting_statuses(request: Request) -> tuple[str, ...]:
    """The statuses in which a request waits for the user's answer."""
    return getattr(request.app.state, "waiting_statuses", ())


def get_request_views(request: Request) -> tuple[Any, ...]:
    """The extensions' request views (their fields of the request responses)."""
    extensions = getattr(request.app.state, "extensions", None)
    return tuple(extensions.request_views) if extensions is not None else ()


def get_progress_reporter(request: Request) -> Any | None:
    """Return the wired progress reporter, or ``None`` when not wired yet."""
    return getattr(request.app.state, "progress_reporter", None)


def get_server_settings(request: Request) -> ServerSettings:
    """Return the wired settings of the server."""
    return request.app.state.server_settings


def get_user_settings_service(request: Request) -> UserSettingsService:
    """Return the wired settings service, built on demand when not wired."""
    service = getattr(request.app.state, "user_settings_service", None)
    if service is None:
        extensions = getattr(request.app.state, "extensions", None)
        service = UserSettingsService(
            get_session_factory(request),
            get_settings(),
            extensions.user_settings if extensions is not None else (),
        )
        request.app.state.user_settings_service = service
    return service


def get_retry_handlers(request: Request) -> dict[str, RetryHandler]:
    """The extensions' handlers that repeat a failed request, by source type."""
    extensions = getattr(request.app.state, "extensions", None)
    return extensions.retry_handlers if extensions is not None else {}


def get_navidrome_client(request: Request) -> NavidromeClient:
    """Return the shared Navidrome client created by ``lifespan``."""
    return _wired(request, "navidrome_client")


def get_artist_service(request: Request) -> ArtistService:
    """Return the artist profiles wired into ``app.state``."""
    return _ready(request, "artist_service", "Artist service is not ready")


def get_library_statistics(request: Request) -> LibraryStatistics:
    """Return the LibraryStatistics the lifespan has built."""
    return _wired(request, "library_statistics")


def get_caches(request: Request) -> dict[str, Any]:
    """The caches that may be emptied, by name."""
    return _wired(request, "caches")


def get_weekly_album_service(request: Request) -> WeeklyAlbumService:
    """Return the WeeklyAlbumService the lifespan has built."""
    return _wired(request, "weekly_album_service")


def get_library_service(request: Request) -> LibraryService:
    """Return the wired LibraryService (falls back to on-the-fly wiring).

    When the lifespan did not store ``library_service`` on ``app.state``
    (e.g. isolated contract tests), the service is constructed over the
    shared Navidrome client — same behavior, no hidden state.
    """
    service = getattr(request.app.state, "library_service", None)
    if service is not None:
        return service
    return LibraryService(get_navidrome_client(request))


def get_track_page_service(request: Request) -> TrackPageService:
    """Return the service of the track pages, built on first use."""
    service = getattr(request.app.state, "track_page_service", None)
    if service is None:
        service = TrackPageService(
            get_library_service(request),
            get_session_factory(request),
            Path(get_settings().music_dir),
        )
        request.app.state.track_page_service = service
    return service


def get_storage(request: Request) -> Storage:
    """Return the wired account of the disk (503 when it is not wired)."""
    return _ready(request, "storage", "The disk has not been read yet")


def get_glossary(request: Request) -> Glossary:
    """Return the wired glossary (503 when it is not wired)."""
    return _ready(request, "glossary", "The glossary is not ready")


def get_lyrics_editor(request: Request) -> LyricsEditor:
    """Return the wired editor of lyrics files (503 when it is not wired)."""
    return _ready(request, "lyrics_editor", "Correcting lyrics is not ready")


def get_library_deletion(request: Request) -> LibraryDeletion:
    """Return the wired deletion of the library (503 when it is not wired)."""
    return _ready(request, "library_deletion", "Deleting is not ready")


def get_trim_service(request: Request) -> TrimService:
    """Return the wired trimming of tracks (503 when it is not wired)."""
    return _ready(request, "trim_service", "Trimming is not ready")


def get_singalong(request: Request) -> Singalong:
    """Return the wired singing along (503 when it is not wired)."""
    return _ready(request, "singalong", "Singing along is not ready")


def get_similar_tracks(request: Request) -> SimilarTracksService:
    """Return the wired service of similar tracks (503 when it is not wired)."""
    return _ready(request, "similar_tracks", "Similar tracks are not ready")


def get_rate_limiter(request: Request) -> RateLimiter | None:
    """Return the wired RateLimiter, or ``None`` when not wired yet."""
    return getattr(request.app.state, "rate_limiter", None)


def get_limits(request: Request) -> Limits | None:
    """Return the wired limits of the people, or ``None`` when not wired yet."""
    return getattr(request.app.state, "limits", None)


@asynccontextmanager
async def request_turn(limits: Limits | None, user_id: int) -> AsyncIterator[None]:
    """Make a request of this person inside; ``429`` when they may make none now."""
    if limits is None:
        yield
        return
    try:
        async with limits.request_turn(user_id):
            yield
    except RequestLimitError as error:
        raise ProblemError(
            status.HTTP_429_TOO_MANY_REQUESTS,
            error.code,
            "The limit of requests is reached",
            params={"limit": error.limit},
        ) from None


async def enforce_translation_limit(limits: Limits | None, user_id: int) -> None:
    """``429`` when this person's tokens of the day are spent."""
    if limits is None:
        return
    if limits.paused:
        raise ProblemError(
            status.HTTP_429_TOO_MANY_REQUESTS,
            Problem.TRANSLATION_PAUSED,
            "The budget of the day is spent; translation goes on tomorrow",
        )
    if (await limits.meter(user_id)).spent:
        raise ProblemError(
            status.HTTP_429_TOO_MANY_REQUESTS,
            Problem.TRANSLATION_LIMIT,
            "The translation limit of the day is reached",
        )


def get_audio_service(request: Request) -> AudioService | None:
    """Return the wired AudioService, or ``None`` when not wired yet."""
    return getattr(request.app.state, "audio_service", None)


def get_lyrics_preview_max_lines() -> int:
    """Return the configured cap of non-empty lines for a lyrics preview."""
    return max(MIN_PREVIEW_LINES, get_settings().lyrics_preview_max_lines)


def enforce_rate_limit(limiter: RateLimiter | None, scope: str, user_id: int) -> None:
    """Apply the per-user sliding window for ``scope`` (no-op when unwired).

    Maps ``RateLimitExceededError`` onto HTTP 429 with a ``Retry-After``
    header so routers stay thin.
    """
    if limiter is None:
        return
    try:
        limiter.enforce(scope, user_id)
    except RateLimitExceededError as error:
        raise rate_limit_problem(error) from None
