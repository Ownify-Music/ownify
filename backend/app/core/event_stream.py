"""What happens on the server, told at once to the pages and programs open now.

:class:`EventHub` keeps the open streams of this process and hands each the
events that concern its person. An event only says what to read again: whoever
missed some reads everything anew, so none is kept for later.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import signal
import time
from collections import deque
from collections.abc import Callable, Collection, Iterator, Mapping
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from typing import Any

from app.access.people import People
from app.db.request_changes import RequestChange

logger = logging.getLogger(__name__)

MAX_STREAMS = 5
MAX_WAITING = 100
# samples of the progress of one request or job
SAMPLE_SECONDS = 1.0
_REMEMBERED_SAMPLES = 1000
_REQUEST_ID = re.compile(r"[0-9a-f]{32}")


# what clients may rely on: name of the event → its data (JSON Schema)
_TEXT = {"type": "string"}
EVENTS: dict[str, dict[str, Any]] = {
    "request": {
        "id": _TEXT,
        "parent_id": {"type": ["string", "null"]},
        "status": {"type": ["string", "null"]},
        "progress": {"type": ["integer", "null"]},
        "own": {"type": "boolean"},
    },
    "question": {"request_id": _TEXT},
    "library": {},
    "settings": {},
    "job": {"id": _TEXT, "state": _TEXT},
    "replaced": {},
}


@dataclass(frozen=True)
class Event:
    """Its name, and what a client needs to know what to read again."""

    name: str
    data: Mapping[str, Any] = field(default_factory=dict)

    def encode(self) -> bytes:
        text = json.dumps(dict(self.data), ensure_ascii=False, separators=(",", ":"))
        return f"event: {self.name}\ndata: {text}\n\n".encode()


# the last event of a stream that gave way to a newer one: do not come back
REPLACED = Event("replaced")


class StreamEndedError(Exception):
    """Nothing more comes on this stream."""


class Stream:
    """The events waiting for one open page or program."""

    def __init__(self, telegram_user_id: int, device_id: str | None) -> None:
        self.telegram_user_id = telegram_user_id
        self.device_id = device_id
        self._waiting: deque[Event] = deque()
        self._woken = asyncio.Event()
        self._ended = False

    def put(self, event: Event) -> None:
        if self._ended or event in self._waiting:
            return
        if len(self._waiting) >= MAX_WAITING:
            # it takes nothing: a new stream reads everything anew
            self._waiting.clear()
            self.end()
            return
        self._waiting.append(event)
        self._woken.set()

    def end(self) -> None:
        """No event after those that wait already."""
        self._ended = True
        self._woken.set()

    async def next(self, seconds: float) -> Event | None:
        """The next event; ``None`` when none came in ``seconds``.

        Raises:
            StreamEndedError: the stream is over.
        """
        if not self._waiting and not self._ended:
            self._woken.clear()
            with suppress(TimeoutError):
                async with asyncio.timeout(seconds):
                    await self._woken.wait()
        if self._waiting:
            return self._waiting.popleft()
        if self._ended:
            raise StreamEndedError
        return None


class EventHub:
    """Hands every event to the streams of the people it concerns.

    Everything here runs in the event loop of the backend.
    """

    def __init__(
        self,
        people: People,
        waiting_statuses: Collection[str] = (),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """``waiting_statuses``: those in which a request waits for its user."""
        self._people = people
        self._waiting_statuses = frozenset(waiting_statuses)
        self._clock = clock
        self._streams: list[Stream] = []
        self._sampled_at: dict[str, float] = {}
        self._closed = False

    # ─── Streams ──────────────────────────────────────────────────────────────

    def open(self, telegram_user_id: int, device_id: str | None = None) -> Stream:
        """A stream for this person; their oldest gives way to a sixth one."""
        stream = Stream(telegram_user_id, device_id)
        if self._closed:
            stream.end()
            return stream
        own = [s for s in self._streams if s.telegram_user_id == telegram_user_id]
        for oldest in own[: max(0, len(own) - MAX_STREAMS + 1)]:
            oldest.put(REPLACED)
            self.leave(oldest)
        self._streams.append(stream)
        return stream

    def leave(self, stream: Stream) -> None:
        stream.end()
        if stream in self._streams:
            self._streams.remove(stream)

    def end_person(self, telegram_user_id: int) -> None:
        """Somebody has no access any more."""
        self._end(lambda stream: stream.telegram_user_id == telegram_user_id)

    def end_device(self, device_id: str) -> None:
        """A device was signed out."""
        self._end(lambda stream: stream.device_id == device_id)

    def close(self) -> None:
        """End every stream: the backend stops."""
        self._closed = True
        self._end(lambda _stream: True)

    def _end(self, concerns: Callable[[Stream], bool]) -> None:
        for stream in [s for s in self._streams if concerns(s)]:
            self.leave(stream)

    # ─── Events ───────────────────────────────────────────────────────────────

    def request_changed(self, change: RequestChange) -> None:
        """A request is in another state."""
        self._tell_request(
            change.telegram_user_id, change.id, change.parent_id, change.status, None
        )
        if change.status in self._waiting_statuses:
            self._tell(
                Event("question", {"request_id": change.id}), change.telegram_user_id
            )

    def message_sent(
        self, telegram_user_id: int, subject: str, payload: Mapping[str, Any]
    ) -> None:
        """The bot is told something about ``subject``, maybe a request."""
        if _REQUEST_ID.fullmatch(subject) and self._sample_due(subject):
            percent = payload.get("percent")
            self._tell_request(telegram_user_id, subject, None, None, percent)

    def library_changed(self) -> None:
        self._tell(Event("library"))

    def settings_changed(self, telegram_user_id: int | None = None) -> None:
        """Of one person, or of the server."""
        self._tell(Event("settings"), telegram_user_id)

    def job_changed(self, telegram_user_id: int, job_id: str, state: str) -> None:
        """The job of a module's container."""
        if state != "running" or self._sample_due(job_id):
            self._tell(Event("job", {"id": job_id, "state": state}), telegram_user_id)

    def _tell_request(
        self,
        owner: int,
        request_id: str,
        parent_id: str | None,
        status: str | None,
        progress: int | None,
    ) -> None:
        """To its owner, and to the administrators, who see everybody's queue."""
        for stream in tuple(self._streams):
            own = stream.telegram_user_id == owner
            if own or self._people.is_admin(stream.telegram_user_id):
                data = {
                    "id": request_id,
                    "parent_id": parent_id,
                    "status": status,
                    "progress": progress,
                    "own": own,
                }
                stream.put(Event("request", data))

    def _tell(self, event: Event, telegram_user_id: int | None = None) -> None:
        for stream in tuple(self._streams):
            if telegram_user_id in (None, stream.telegram_user_id):
                stream.put(event)

    def _sample_due(self, subject: str) -> bool:
        """Whether the last sample of this request or job is long enough ago."""
        now = self._clock()
        if now - self._sampled_at.get(subject, -SAMPLE_SECONDS) < SAMPLE_SECONDS:
            return False
        if len(self._sampled_at) >= _REMEMBERED_SAMPLES:
            self._sampled_at.clear()
        self._sampled_at[subject] = now
        return True


@contextmanager
def closed_on_signal(hub: EventHub) -> Iterator[None]:
    """End the streams as soon as the process is asked to stop.

    The server waits for every open answer before it lets the application shut
    down, and a stream is an answer that never ends by itself.
    """
    loop = asyncio.get_running_loop()
    before: dict[int, Any] = {}

    def stop(number: int, frame: Any) -> None:
        loop.call_soon_threadsafe(hub.close)
        handler = before.get(number)
        if callable(handler):
            handler(number, frame)

    for number in (signal.SIGTERM, signal.SIGINT):
        # not the main thread: a test, whose streams end with it
        with suppress(ValueError):
            before[number] = signal.signal(number, stop)
    try:
        yield
    finally:
        for number, handler in before.items():
            # the server may have put back its own meanwhile
            if signal.getsignal(number) is stop:
                signal.signal(number, handler)


__all__ = [
    "EVENTS",
    "Event",
    "EventHub",
    "Stream",
    "StreamEndedError",
    "closed_on_signal",
]
