"""Request status values shared by every domain that writes ``requests.status``.

The core's state machine is queued → importing → imported →
processing_lyrics → a terminal state; extensions insert their own statuses
before ``importing`` (``ExtensionRegistry.add_statuses``), and the
application's full order is kept on ``app.state.request_statuses``. Terminal
states are sticky: conditional ``UPDATE``s never write over them.
"""

from __future__ import annotations

STATUS_QUEUED = "queued"
STATUS_IMPORTING = "importing"
STATUS_IMPORTED = "imported"
STATUS_PROCESSING_LYRICS = "processing_lyrics"
STATUS_COMPLETED = "completed"
STATUS_COMPLETED_PARTIAL = "completed_partial"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

TERMINAL_STATES = frozenset(
    {STATUS_COMPLETED, STATUS_COMPLETED_PARTIAL, STATUS_FAILED, STATUS_CANCELLED}
)
# Terminal states in which the request delivered music.
COMPLETED_STATES = frozenset({STATUS_COMPLETED, STATUS_COMPLETED_PARTIAL})

# The core's statuses in the order a request passes them.
CORE_ORDER: tuple[str, ...] = (
    STATUS_QUEUED,
    STATUS_IMPORTING,
    STATUS_IMPORTED,
    STATUS_PROCESSING_LYRICS,
    STATUS_COMPLETED,
    STATUS_COMPLETED_PARTIAL,
    STATUS_FAILED,
    STATUS_CANCELLED,
)


def active_statuses(order: tuple[str, ...]) -> tuple[str, ...]:
    """The non-terminal statuses of ``order``, in order."""
    return tuple(status for status in order if status not in TERMINAL_STATES)
