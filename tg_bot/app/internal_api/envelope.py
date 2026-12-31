"""A notification as the backend sends it to ``/internal/notify``."""

from typing import Any

from pydantic import BaseModel, Field


class NotifyEnvelope(BaseModel):
    """Notification envelope sent by the backend."""

    type: str = Field(..., examples=["lyrics_completed"])
    request_id: str = Field(..., min_length=1)
    telegram_user_id: int
    # the recipient's interface language; English when missing or unknown
    locale: str | None = None
    # sent without a sound (a quiet hour of the recipient)
    silent: bool = False
    payload: dict[str, Any] = Field(default_factory=dict)

    def card(self) -> tuple[int, int] | None:
        """The chat and the message of the request's card, if it has one."""
        chat_id = self.payload.get("telegram_chat_id")
        message_id = self.payload.get("telegram_message_id")
        if chat_id is None or message_id is None:
            return None
        return int(chat_id), int(message_id)


class NotifyResponse(BaseModel):
    """Acknowledgement returned to the backend."""

    status: str = "queued"
