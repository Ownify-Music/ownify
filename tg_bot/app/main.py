"""Bot entrypoint: run long polling and the internal uvicorn server concurrently.

Shutdown has ONE owner: aiogram (``handle_signals=False``) and uvicorn
(:class:`_InternalServer`) install no signal handlers of their own; ``main``
turns SIGTERM / SIGINT into a stop event that stops polling AND the server.
The server's shutdown waits for in-flight notification deliveries before the
bot session closes. With competing handlers a ``docker stop`` could stop one
half and leave the other running until the container is killed.
"""

import asyncio
import contextlib
import logging
import signal
import sys
from collections.abc import Iterator

import uvicorn
from aiogram import Bot, Dispatcher
from rich.console import Console
from rich.logging import RichHandler

from app.config import Settings, get_settings
from app.core.access import AccessList
from app.core.backend_client import BackendClient
from app.core.factory import create_bot, create_dispatcher
from app.core.middlewares.locale import LocaleCache
from app.core.remote_extensions import RemoteContainers
from app.core.shown_codes import ShownCodes
from app.core.telegram_profile import TelegramProfile
from app.extensions import BotRegistry
from app.internal_api.server import create_internal_server

logger = logging.getLogger(__name__)

# Upper bound for polling and the server to finish once a stop is requested.
SHUTDOWN_TIMEOUT_SECONDS = 20.0


class _InternalServer(uvicorn.Server):
    """uvicorn server that leaves signal handling to ``main``."""

    @contextlib.contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _setup_logging(level: str) -> None:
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


async def _on_polling_started() -> None:
    logger.info("polling started")


async def _run_polling(
    bot: Bot,
    dispatcher: Dispatcher,
    settings: Settings,
    backend_client: BackendClient,
) -> None:
    logger.info("starting bot with long polling")
    await dispatcher.start_polling(
        bot,
        allowed_updates=dispatcher.resolve_used_update_types(),
        handle_signals=False,
        close_bot_session=False,
        settings=settings,
        backend_client=backend_client,
    )


def _build_server(
    bot: Bot,
    settings: Settings,
    backend_client: BackendClient,
    extensions: BotRegistry,
    locales: LocaleCache,
    remotes: RemoteContainers,
    access: AccessList,
    shown_codes: ShownCodes,
) -> uvicorn.Server:
    app = create_internal_server(
        bot,
        settings,
        backend_client,
        extensions,
        locales,
        remotes,
        access,
        shown_codes,
    )
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=settings.tg_bot_internal_port,
        log_level="warning",
    )
    return _InternalServer(config)


def install_stop_signals(stop: asyncio.Event) -> None:
    """Set ``stop`` on SIGTERM / SIGINT (Windows: plain signal handlers)."""
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except (NotImplementedError, RuntimeError):
            signal.signal(sig, lambda *_args: loop.call_soon_threadsafe(stop.set))


async def run_until_stopped(
    dispatcher: Dispatcher,
    server: uvicorn.Server,
    polling: asyncio.Task[None],
    serving: asyncio.Task[None],
    stop: asyncio.Event,
) -> None:
    """Wait for a stop signal or either half ending, then stop both halves.

    The first exception of a half that crashed is re-raised after the other
    half has stopped, so the container exits non-zero and restarts.
    """
    stopping = asyncio.create_task(stop.wait())
    await asyncio.wait(
        {polling, serving, stopping}, return_when=asyncio.FIRST_COMPLETED
    )
    stopping.cancel()
    logger.info("stopping the bot")
    server.should_exit = True
    with contextlib.suppress(RuntimeError):  # polling already finished
        await dispatcher.stop_polling()
    done, pending = await asyncio.wait(
        {polling, serving}, timeout=SHUTDOWN_TIMEOUT_SECONDS
    )
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    for task in done:
        if not task.cancelled() and task.exception() is not None:
            raise task.exception()  # type: ignore[misc]


async def main() -> None:
    settings = get_settings()
    _setup_logging(settings.log_level)

    if not settings.telegram_bot_token:
        logger.error("TELEGRAM_BOT_TOKEN is not set. Bot cannot start.")
        raise SystemExit(1)

    bot = create_bot(
        settings.telegram_bot_token,
        proxy=settings.telegram_proxy,
        api_url=settings.telegram_api_url,
    )
    dispatcher = create_dispatcher(settings)
    backend_client = BackendClient(
        base_url=settings.backend_base_url,
        internal_token=settings.backend_internal_token,
    )
    dispatcher["access"].backend_client = backend_client
    dispatcher.startup.register(_on_polling_started)
    profile = TelegramProfile(
        bot,
        backend_client,
        commands=dispatcher["extensions"].commands,
        user_ids=settings.telegram_allowed_user_ids,
        mini_app_url=settings.mini_app_url,
    )
    dispatcher["locales"].on_change = profile.language_changed

    stop = asyncio.Event()
    install_stop_signals(stop)
    try:
        server = _build_server(
            bot,
            settings,
            backend_client,
            dispatcher["extensions"],
            dispatcher["locales"],
            dispatcher["remotes"],
            dispatcher["access"],
            dispatcher["shown_codes"],
        )
        logger.info(
            "starting internal server on 0.0.0.0:%d", settings.tg_bot_internal_port
        )
        polling = asyncio.create_task(
            _run_polling(bot, dispatcher, settings, backend_client)
        )
        serving = asyncio.create_task(server.serve())
        profile.start()
        await run_until_stopped(dispatcher, server, polling, serving, stop)
    finally:
        await profile.aclose()
        await backend_client.aclose()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("bot stopped")
