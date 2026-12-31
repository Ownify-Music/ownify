"""FastAPI application factory for the Ownify backend."""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from functools import partial
from typing import Any

from fastapi import FastAPI
from rich.console import Console
from rich.logging import RichHandler

from app.api.v1.request_detail import declare_view_fields
from app.api.v1.router import router as v1_router
from app.checks.board import CheckBoard
from app.checks.core import CoreChecks
from app.checks.watch import TASK as CHECKS_TASK
from app.checks.watch import CheckWatch
from app.config import get_settings
from app.core.audit_log import audit_log
from app.core.backup_care import TASK as CARE_TASK
from app.core.event_stream import closed_on_signal
from app.core.notification_gate import MORNING_TASK, MorningPost
from app.core.problems import register_problem_handlers
from app.core_services import CoreServices
from app.db.base import SessionFactory, engine
from app.db.migrations import run_startup_migrations
from app.db.request_changes import on_request_change
from app.extensions import ExtensionRegistry, load_extensions
from app.extensions.runtime import (
    dormant_migrations,
    request_statuses,
    run_before_migrations,
    start_extensions,
    stop_extensions,
    waiting_statuses,
)
from app.health import router as health_router
from app.inbox.service import WATCH_TASK
from app.library.disk_watch import TASK as DISK_TASK
from app.library.disk_watch import DiskWatch
from app.library.scanner import SCHEDULER_TASK, owner_id
from app.library.weekly_album import TASK as WEEKLY_ALBUM_TASK
from app.lyrics.lyrics_cache import CLEANUP_TASK
from app.remote.actions import SWEEP_TASK
from app.remote.directory import TASK as REMOTE_TASK
from app.trim.service import MEASURE_TASK

logger = logging.getLogger(__name__)


def _init_logging(level: str) -> None:
    """Configure root structured logging once per process using Rich."""

    console = Console(file=sys.stderr, force_terminal=True, width=160)
    logging.basicConfig(
        level=level.upper(),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(
                console=console,
                rich_tracebacks=True,
                show_time=True,
                show_level=True,
                show_path=False,
                markup=False,
            )
        ],
        force=True,
    )

    for noisy_logger in ("httpx", "httpcore", "uvicorn.access"):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle hook.

    On startup: configure logging, run the extensions' before-migration hooks
    and the Alembic startup migrations (the only schema path — upgrade /
    stamp / fresh), instantiate a single shared ``httpx.AsyncClient`` plus
    every core service, the TaskManager and the request pipeline, store them
    on ``app.state``, start the extensions (their services, then their
    tasks) and spawn the startup recovery. On shutdown: stop the
    TaskManager, the extensions and the shared HTTP client, and dispose the
    database engine.
    """
    settings = get_settings()
    _init_logging(settings.log_level)
    stop_audit_log = audit_log(settings)
    logger.info("startup: backend booting (log_level=%s)", settings.log_level)

    if not settings.telegram_bot_token.strip():
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is empty; the backend refuses to start — "
            "Mini App initData would be signed with a public key"
        )
    if settings.tma_dev_mode:
        logger.warning("TMA_DEV_MODE is enabled — NEVER use in production")

    extensions: ExtensionRegistry = app.state.extensions
    await run_before_migrations(extensions, engine, settings.database_path)
    await run_startup_migrations(
        engine,
        settings.database_path,
        [migration.path for migration in extensions.migrations],
        dormant_migrations(extensions),
    )

    core = CoreServices(app.state, settings, extensions)
    await core.build()

    logger.info(
        "startup: core services wired (http_client=%s)", type(core.http_client).__name__
    )
    logger.info(
        "startup: TaskManager ready (max_concurrency=%d)",
        core.task_manager.max_concurrency,
    )
    logger.info(
        "startup: rate limiting %s (search=%s requests=%s)",
        "enabled" if settings.rate_limit_enabled else "disabled",
        settings.rate_limit_search,
        settings.rate_limit_requests,
    )
    logger.info(
        "startup: CJK romanization %s",
        "enabled" if settings.lyrics_cjk_romanize else "disabled",
    )

    check_board = CheckBoard(
        [
            (None, CoreChecks(app.state, settings)),
            *(
                (item.owner, partial(item.checks, app.state))
                for item in extensions.checks
            ),
        ]
    )
    app.state.check_board = check_board
    check_watch = CheckWatch(
        check_board,
        SessionFactory,
        core.tell_admins,
        settings.health_check_interval_minutes,
    )

    await start_extensions(extensions, app.state, core.task_manager)
    logger.info("startup complete")

    handlers = [_bound(handler, app.state) for handler in extensions.recovery_handlers]
    await core.task_manager.spawn("recovery:startup", core.recovery.run(handlers))
    await _start_tasks(core, check_watch)
    stop_telling = on_request_change(core.events.request_changed)

    with closed_on_signal(core.events):
        yield

    stop_telling()
    core.events.close()
    await core.task_manager.shutdown()
    await core.similar_tracks.stop()
    await core.artist_service.stop()
    await stop_extensions(extensions, app.state)
    await core.rescan.stop()
    await core.http_client.aclose()
    await engine.dispose()
    logger.info("shutdown: backend stopped")
    stop_audit_log()


async def _start_tasks(core: CoreServices, check_watch: CheckWatch) -> None:
    """Everything that runs beside the requests until the backend stops."""
    spawn = core.task_manager.spawn
    await spawn(
        SCHEDULER_TASK,
        core.library_scanner.run_scheduler(core.task_manager),
        supervisor=True,
    )

    await spawn(MEASURE_TASK, core.trims.measure_known(), supervisor=True)

    await spawn(WATCH_TASK, core.inbox.run_watch(core.task_manager), supervisor=True)

    if core.artist_service.enabled:
        await spawn("artists:refresh", core.artist_service.run(), supervisor=True)

    disk_watch = DiskWatch(
        core.storage, SessionFactory, core.notifier, owner_id(core.settings)
    )
    if disk_watch.enabled:
        await spawn(DISK_TASK, disk_watch.run(), supervisor=True)

    morning_post = MorningPost(
        SessionFactory,
        core.notification_gate,
        core.notifier.deliver,
        core.people.allowed,
    )
    await spawn(MORNING_TASK, morning_post.run(), supervisor=True)
    await spawn(CHECKS_TASK, check_watch.run(), supervisor=True)

    if core.weekly_album_service.enabled:
        await spawn(WEEKLY_ALBUM_TASK, core.weekly_album_service.run(), supervisor=True)

    if core.remote_directory.names:
        await spawn(REMOTE_TASK, core.remote_directory.run(), supervisor=True)
        await spawn(SWEEP_TASK, core.remote_actions.run(), supervisor=True)

    if core.settings.backup_enabled:
        await spawn("backup:scheduler", core.backup_service.run_scheduler())
        await spawn(CARE_TASK, core.backup_care.run())

    if core.lyrics_cache.enabled:
        await spawn(CLEANUP_TASK, core.lyrics_cache.run(), supervisor=True)

    await spawn("library:navidrome-login", core.navidrome_client.check_login())


def _bound(handler: Any, state: Any) -> Any:
    """``handler(state)`` as a no-argument coroutine function."""

    async def run() -> None:
        await handler(state)

    return run


def create_app(extensions: ExtensionRegistry | None = None) -> FastAPI:
    """Build and return the configured ASGI application.

    ``extensions`` defaults to the installed ones ``ENABLED_EXTENSIONS`` names.
    """
    if extensions is None:
        extensions = load_extensions()
    app = FastAPI(title="Ownify Backend", version="1.1.0", lifespan=lifespan)
    app.state.extensions = extensions
    app.state.request_statuses = request_statuses(extensions)
    app.state.waiting_statuses = waiting_statuses(extensions)
    register_problem_handlers(app)
    app.include_router(health_router)
    app.include_router(v1_router)
    for item in extensions.routers:
        app.include_router(item.router, prefix=item.prefix)
    _declare_request_views(app, extensions)
    return app


def _declare_request_views(app: FastAPI, extensions: ExtensionRegistry) -> None:
    """Let the API document declare the extensions' response and setting fields."""
    views = (
        *extensions.request_views,
        *(item.schema_view() for item in extensions.user_settings),
    )
    if not views:
        return

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            app.openapi_schema = declare_view_fields(FastAPI.openapi(app), views)
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]


app = create_app()
