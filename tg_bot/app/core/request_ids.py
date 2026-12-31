"""The request-id format the bot accepts from users before calling the backend.

Backend request ids are UUID4 hex strings (32 hexadecimal characters). Any
user-supplied id is checked here BEFORE it is put into a backend URL: the
bot calls the backend with the internal token, so an unchecked value like
``../search?q=x`` would reach other internal endpoints.
"""

import re

REQUEST_ID_RE = re.compile(r"[0-9a-f]{32}", re.IGNORECASE)


def is_request_id(value: str | None) -> bool:
    """Whether ``value`` is a well-formed request id (32 hex characters)."""
    return value is not None and REQUEST_ID_RE.fullmatch(value) is not None
