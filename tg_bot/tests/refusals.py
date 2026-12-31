"""Refusals of the backend and of Telegram, as their clients raise them."""

from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import EditMessageText

from app.core.backend_client import BackendError


def refused(status_code: int, code: str, /, **params: object) -> BackendError:
    """A refusal with a problem code; its English detail is never shown."""
    return BackendError(status_code, "internal wording", code, dict(params))


NOT_YOURS = refused(403, "not_owner")
NOT_YOURS_TEXT = "⚠️ This belongs to another user"
NO_REQUEST = refused(404, "request_not_found")
NO_REQUEST_TEXT = "⚠️ There is no such request"
RUNNING = refused(409, "already_running", what="lyrics")
RUNNING_TEXT = "⚠️ The lyrics are already being processed: wait until it finishes"
WRONG_STATE = refused(409, "wrong_state", status="importing")
WRONG_STATE_TEXT = "⚠️ The request is still in progress: wait until it finishes"
RATE_LIMITED = refused(429, "rate_limited", seconds=5)
RATE_LIMITED_TEXT = "⚠️ Too many requests: try again in 5 seconds"
DISABLED = refused(409, "translation_disabled")
DISABLED_TEXT = "⚠️ Translation is disabled on this server"
# a failure that has no code: the detail is all there is
CRASHED = BackendError(500, "boom <1>")
CRASHED_TEXT = "⚠️ That did not work: boom &lt;1&gt;"

NOT_EDITABLE = TelegramBadRequest(
    method=EditMessageText(text="x"), message="Bad Request: message can't be edited"
)
