"""Internal FastAPI server: health checks and backend notification intake.

Every notification type is a :class:`~app.internal_api.kinds.NotificationKind`
(the core's and the extensions', :func:`notification_kinds`): it renders the
text and says whether the message is a progress sample, a question, a final
summary, and which buttons the card carries. A
:class:`~app.internal_api.delivery.Delivery` sends it.
"""

import asyncio
import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from aiogram import Bot
from fastapi import Depends, FastAPI, Header, HTTPException, status

from app.config import Settings
from app.core.access import AccessList
from app.core.backend_client import BackendClient
from app.core.middlewares.locale import LocaleCache
from app.core.remote_extensions import RemoteContainers
from app.core.shown_codes import ShownCodes
from app.extensions import BotRegistry
from app.internal_api.delivery import (
    DELIVERY_DRAIN_SECONDS,
    Delivery,
    drain_deliveries,
)
from app.internal_api.envelope import NotifyEnvelope, NotifyResponse
from app.internal_api.messages import notification_kinds
from app.internal_api.progress import ProgressDebouncer

logger = logging.getLogger(__name__)


def _require_configured_token(settings: Settings) -> None:
    """Refuse to build the server without ``BACKEND_INTERNAL_TOKEN``.

    An empty token would let any caller with an empty header push messages
    through the bot.
    """
    if not settings.backend_internal_token.strip():
        raise RuntimeError(
            "BACKEND_INTERNAL_TOKEN is empty; the internal notify API refuses "
            "to start without it (set it in the root .env)"
        )


def _check_internal_token(provided: str | None, expected: bytes) -> None:
    """Reject a missing or wrong ``X-Internal-Token`` (constant-time compare)."""
    if provided is None or not hmac.compare_digest(provided.encode("utf-8"), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal token",
        )


async def _check_recipient(envelope: NotifyEnvelope, access: AccessList) -> None:
    """Reject a notification addressed to somebody without access."""
    if await access.allows(envelope.telegram_user_id):
        return
    logger.warning(
        "notification for a user without access rejected (type=%s, request_id=%s)",
        envelope.type,
        envelope.request_id,
    )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Recipient is not an allowed user",
    )


def create_internal_server(
    bot: Bot,
    settings: Settings,
    backend_client: BackendClient,
    extensions: BotRegistry | None = None,
    locales: LocaleCache | None = None,
    remotes: RemoteContainers | None = None,
    access: AccessList | None = None,
    shown_codes: ShownCodes | None = None,
) -> FastAPI:
    """Build the internal FastAPI app sharing the polling `Bot` instance.

    Refuses to start without ``BACKEND_INTERNAL_TOKEN``; ``/internal/notify``
    compares the token constant-time and accepts only recipients with access.
    It delivers the core's notification types and those of ``extensions``; any
    other type is logged and ignored.
    A message is written in the envelope's ``locale``, which also refreshes
    ``locales``.
    """
    _require_configured_token(settings)
    kinds = notification_kinds(extensions, settings.mini_app_url)
    tasks: set[asyncio.Task[None]] = set()

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await drain_deliveries(tasks, DELIVERY_DRAIN_SECONDS)

    app = FastAPI(title="Ownify tg_bot internal server", lifespan=_lifespan)
    people = access or AccessList(settings.telegram_allowed_user_ids, backend_client)
    delivery = Delivery(
        bot,
        backend_client,
        debouncer=ProgressDebouncer(
            min_interval=settings.progress_edit_min_interval,
            min_delta=settings.progress_edit_min_delta,
        ),
        remotes=remotes or RemoteContainers(),
        access=people,
    )
    app.state.delivery = delivery
    expected_token = settings.backend_internal_token.encode("utf-8")

    async def _require_internal_token(
        x_internal_token: str | None = Header(default=None),
    ) -> None:
        _check_internal_token(x_internal_token, expected_token)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/internal/notify",
        status_code=status.HTTP_202_ACCEPTED,
        response_model=NotifyResponse,
        dependencies=[Depends(_require_internal_token)],
    )
    async def notify(envelope: NotifyEnvelope) -> NotifyResponse:
        await _check_recipient(envelope, people)
        if locales is not None:
            locales.refresh(envelope.telegram_user_id, envelope.locale)
        if shown_codes is not None and envelope.type == "device_signed_in":
            shown_codes.used(envelope.telegram_user_id)
        kind = kinds.get(envelope.type)
        if kind is None:
            logger.warning(
                "unknown notification type ignored: %s (request_id=%s)",
                envelope.type,
                envelope.request_id,
            )
            return NotifyResponse()
        task = asyncio.create_task(delivery.deliver(envelope, kind))
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return NotifyResponse()

    return app
