"""What happens on the server, as named events for whoever keeps count.

``record("llm_call", model=…, duration_ms=…)`` hands an event to every reader:
the audit log writes it down, a module may count it. Without a reader it costs
nothing, and a reader that fails stops nothing.

Events and their fields (a field nobody knows is left out):

- ``status``: ``status`` of the request it belongs to;
- ``file_written``: ``what`` (audio, tags, lyrics), ``path``;
- ``http_call``: ``service`` (host), ``method``, ``path``, ``status`` or
  ``error``, ``duration_ms``;
- ``llm_call``: ``model``, ``prompt_tokens``, ``completion_tokens``,
  ``cost_usd``, ``duration_ms``; one that failed has ``error`` instead;
- ``lyrics_search``: ``provider``, ``result`` (found, nothing, failed);
- ``lyrics_run``: ``tracks``, ``duration_ms``;
- ``provider_result``: ``provider``, ``result``, ``quality``;
- ``device``: ``what`` (signed_in, ended, codes_guessed), ``kind``.

Which request, track and person the work is for is known to the running task
(:func:`working_on`), so no event has to be told.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import Any

logger = logging.getLogger(__name__)

# ``(event, fields)``; may be called from any thread
Reader = Callable[[str, Mapping[str, Any]], None]

_readers: list[Reader] = []


@dataclass(frozen=True)
class Work:
    """What the running task works on."""

    request_id: str | None = None
    track_id: int | None = None
    telegram_user_id: int | None = None
    # a module whose container asked for it
    extension: str | None = None


_NOTHING = Work()
_work: ContextVar[Work] = ContextVar("work", default=_NOTHING)


def current_work() -> Work:
    return _work.get()


@contextmanager
def working_on(**fields: Any) -> Iterator[None]:
    """Name what the enclosed work, and the tasks it starts, is for."""
    token = _work.set(replace(_work.get(), **fields))
    try:
        yield
    finally:
        _work.reset(token)


def add_reader(reader: Reader) -> Callable[[], None]:
    """Hand every event to ``reader``; the answer takes it away again."""
    _readers.append(reader)

    def remove() -> None:
        if reader in _readers:
            _readers.remove(reader)

    return remove


def record(event: str, **fields: Any) -> None:
    """Tell every reader; never raises."""
    if not _readers:
        return
    known = {name: value for name, value in fields.items() if value is not None}
    for reader in tuple(_readers):
        try:
            reader(event, known)
        except Exception:  # noqa: BLE001 - counting never stops the work
            logger.debug("a reader of the journal failed", exc_info=True)
