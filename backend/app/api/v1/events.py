"""``GET /tma/events``: what changes, as server-sent events."""

from __future__ import annotations

import time
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.api.deps import get_event_hub, verify_tma_user
from app.core.event_stream import EventHub, StreamEndedError
from app.core.problems import ProblemError
from app.core.tma_auth import TmaUser

router = APIRouter(prefix="/tma", tags=["tma"])

# a proxy closes a connection nothing comes on
HEARTBEAT_SECONDS = 25.0
# a session may have ended or run out meanwhile
CHECK_SECONDS = 300.0
_COMMENT = b":\n\n"


@router.get(
    "/events",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}}},
)
async def events(
    request: Request,
    user: TmaUser = Depends(verify_tma_user),
    hub: EventHub = Depends(get_event_hub),
) -> StreamingResponse:
    """Events until the client leaves or the person's session ends.

    Each names what to read again: ``request``, ``question``, ``library``,
    ``settings``, ``job``. ``replaced`` is the last one of a stream that gave
    way to a newer one of the same person.
    """
    return StreamingResponse(
        _lines(hub, user.id, request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


async def _lines(
    hub: EventHub, telegram_user_id: int, request: Request
) -> AsyncIterator[bytes]:
    # here, not in the route: a client that has left already gets no stream
    stream = hub.open(telegram_user_id, request.state.device_id)
    try:
        # the client knows by it that the stream is open
        yield _COMMENT
        checked_at = time.monotonic()
        while True:
            event = await stream.next(HEARTBEAT_SECONDS)
            if time.monotonic() - checked_at >= CHECK_SECONDS:
                if not await _still_allowed(request):
                    return
                checked_at = time.monotonic()
            yield _COMMENT if event is None else event.encode()
    except StreamEndedError:
        return
    finally:
        hub.leave(stream)


async def _still_allowed(request: Request) -> bool:
    try:
        await verify_tma_user(request, request.headers.get("x-telegram-init-data"))
    except ProblemError:
        return False
    return True
