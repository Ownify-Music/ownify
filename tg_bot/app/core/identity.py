"""Identity of the user behind an incoming update."""

from aiogram.types import Message


def require_user_id(message: Message) -> int:
    """Return the sender's Telegram id; raise when the message has no sender.

    The id is sent to the backend as the acting user of every per-request
    call, so a missing sender must never fall back to a placeholder.
    """
    if message.from_user is None:
        raise ValueError("message has no sender")
    return message.from_user.id
