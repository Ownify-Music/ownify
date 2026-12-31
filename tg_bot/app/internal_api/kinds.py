"""How the bot delivers one notification type of ``/internal/notify``.

A :class:`NotificationKind` renders the payload and says how the message
behaves on the request's card: which buttons it carries, whether it is a
progress sample, a question or a final summary. The core declares its own
types (:func:`app.internal_api.messages.core_kinds`); extensions add theirs
through ``BotRegistry.add_notification_handler``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from aiogram.types import InlineKeyboardMarkup

Payload = Mapping[str, Any]
Render = Callable[[Payload], str]
# ``keyboard(request_id, payload)``: the buttons of the card, or ``None``
Keyboard = Callable[[str, Payload], InlineKeyboardMarkup | None]


@dataclass(frozen=True)
class NotificationKind:
    """One notification type.

    - ``render``: the message text (HTML) of a payload;
    - ``keyboard``: the card's buttons; without it a card edit removes them;
    - ``progress``: a sample of a stream — debounced, never retried when
      rate-limited, dropped when the request has no card;
    - ``terminal``: the request sends nothing after it; its progress state is
      forgotten;
    - ``question``: it asks the user something; sent without a card, it
      becomes the request's card;
    - ``opens_card``: sent without a card, it becomes the request's card
      (the first message of a request made outside the chat), so the
      notifications after it edit one message;
    - ``standalone``: it belongs to no request: always a message of its own,
      with its buttons;
    - ``rerun``: something was done again for a request that had finished: a
      message of its own, and the card changes as well;
    - ``silent``: sent without a sound;
    - ``translatable``: a final summary that offers `[ 🌐 Translate ]` for
      its untranslated tracks;
    - ``shareable``: a final summary of a release that offers `[ Share ]`
      when somebody else uses the server too.
    """

    render: Render
    keyboard: Keyboard | None = None
    progress: bool = False
    terminal: bool = False
    question: bool = False
    translatable: bool = False
    shareable: bool = False
    opens_card: bool = False
    standalone: bool = False
    rerun: bool = False
    silent: bool = False
