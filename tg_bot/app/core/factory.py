"""Bot and Dispatcher construction, router registration."""

import logging
from urllib.parse import urlsplit

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import PRODUCTION, TelegramAPIServer
from aiogram.enums import ParseMode

from app.config import Settings
from app.core.access import AccessList
from app.core.handlers.fallback import router as fallback_router
from app.core.handlers.start import router as start_router
from app.core.middlewares.auth import AuthMiddleware
from app.core.middlewares.locale import LocaleCache, LocaleMiddleware
from app.core.remote_extensions import RemoteContainers
from app.core.shown_codes import ShownCodes
from app.extensions import BotRegistry, load_extensions
from app.features.artists.handlers import router as artists_router
from app.features.caches.handlers import router as caches_router
from app.features.devices.handlers import router as devices_router
from app.features.invitations.handlers import router as invitations_router
from app.features.launch.handlers import router as launch_router
from app.features.library.handlers import router as library_router
from app.features.lyrics.handlers import router as lyrics_router
from app.features.monitoring.handlers import router as monitoring_router
from app.features.remote.handlers import router as remote_router
from app.features.retranslate.handlers import router as retranslate_router
from app.features.retry.handlers import router as retry_router
from app.features.server_settings.handlers import router as server_settings_router
from app.features.settings.handlers import router as settings_router
from app.features.sharing.handlers import router as sharing_router
from app.features.silence.handlers import router as silence_router
from app.features.tracking.deletion import router as deletion_router
from app.features.tracking.handlers import router as tracking_router

logger = logging.getLogger(__name__)


PROXY_SCHEMES = ("socks5", "socks4", "http", "https")


def create_bot(token: str, proxy: str = "", api_url: str = "") -> Bot:
    """Create an aiogram `Bot` bound to the given token.

    A non-empty ``proxy`` (``TELEGRAM_PROXY``) routes every Bot API call
    through that SOCKS / HTTP proxy; an unsupported scheme is a startup error
    rather than a silent direct connection. A non-empty ``api_url``
    (``TELEGRAM_API_URL``) names another Bot API server than Telegram's.
    """
    server = PRODUCTION
    if api_url:
        if urlsplit(api_url).scheme.lower() not in ("http", "https"):
            raise ValueError("TELEGRAM_API_URL must start with http:// or https://")
        server = TelegramAPIServer.from_base(api_url)
        logger.info("Bot API server: %s", urlsplit(api_url).hostname)
    if proxy:
        scheme = urlsplit(proxy).scheme.lower()
        if scheme not in PROXY_SCHEMES:
            raise ValueError(
                f"TELEGRAM_PROXY must start with {', '.join(PROXY_SCHEMES)}://"
            )
        logger.info("Bot API calls go through a %s proxy", scheme)
    return Bot(
        token=token,
        session=AiohttpSession(proxy=proxy or None, api=server),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(
    settings: Settings, extensions: BotRegistry | None = None
) -> Dispatcher:
    """Create a `Dispatcher` with the middlewares and all routers.

    The access check runs first, then the user's language is set for
    everything a handler writes (the cache of it is the ``locales`` argument).

    The core's command and button routers come first, the extensions'
    routers (``extensions`` defaults to every extension found in
    ``app/extensions/``) after them, and the core's fallback last: its
    catch-all message and button handlers answer whatever nobody took, so an
    extension's own catch-all (a message intake) still runs before it. The
    launch router registers `/library` and the `/start library` deep-link
    handler — it must precede the start router, whose plain `CommandStart()`
    matches `/start` with ANY arguments and would answer the deep link with
    the welcome text. Its deep-link filter matches only the `library`
    payload, the invitations router's only `inv_…` and the sharing router's
    `al_…` and `req_…`, so every other `/start …` still reaches the welcome
    handler.
    Routers that handle other update types (inline queries) add them to
    `resolve_used_update_types()` automatically.

    The registry is available to handlers as the ``extensions`` argument, the
    people with access as ``access``.
    """
    if extensions is None:
        extensions = load_extensions()
    dispatcher = Dispatcher()
    dispatcher["extensions"] = extensions
    locales = LocaleCache()
    dispatcher["locales"] = locales
    dispatcher["remotes"] = RemoteContainers()
    dispatcher["shown_codes"] = ShownCodes()
    access = AccessList(settings.telegram_allowed_user_ids)
    dispatcher["access"] = access
    dispatcher.update.middleware(AuthMiddleware(access))
    dispatcher.update.middleware(LocaleMiddleware(locales))
    dispatcher.include_routers(
        launch_router,
        invitations_router,
        devices_router,
        sharing_router,
        start_router,
        tracking_router,
        deletion_router,
        silence_router,
        retry_router,
        library_router,
        monitoring_router,
        caches_router,
        artists_router,
        retranslate_router,
        settings_router,
        server_settings_router,
        remote_router,
        lyrics_router,
        *extensions.routers,
        fallback_router,
    )
    return dispatcher
