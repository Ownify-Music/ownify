"""Pure Telegram initData validation (HMAC-SHA256).

No I/O, no settings access, no logging of secrets — the module is fully
unit-testable. The algorithm follows the Telegram Web Apps specification:
the data-check-string is built from every ``key=value`` pair except ``hash``
(sorted alphabetically, joined with newlines), the secret key is
``HMAC-SHA256(key="WebAppData", data=bot_token)``, and the computed
``HMAC-SHA256(key=secret_key, data=data_check_string)`` must equal the
``hash`` field (timing-safe comparison).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qs

from app.core.errors import TmaAuthError

REASON_MISSING_FIELDS = "missing_fields"
REASON_INVALID_SIGNATURE = "invalid_signature"
REASON_EXPIRED = "expired"
REASON_BAD_USER_JSON = "bad_user_json"

# The @telegram-apps SDK's well-known mock hash — accepted ONLY when
# TMA_DEV_MODE is enabled (browser development loop).
MOCK_INITDATA_HASH = "89d6079ad6762351f38c6dbbc41bb53048019256a9443988af7a48bcad16ba31"

_SECRET_KEY_PREFIX = b"WebAppData"

# The longest language tag taken from a client.
MAX_LANGUAGE_CODE_LENGTH = 35

# Tolerated clock skew for an ``auth_date`` slightly in the future (seconds).
FUTURE_SKEW_SECONDS = 60


@dataclass(frozen=True)
class TmaUser:
    """The validated Telegram user extracted from initData."""

    id: int
    first_name: str
    last_name: str | None = None
    username: str | None = None
    photo_url: str | None = None
    is_premium: bool = False
    language_code: str | None = None


def _language_code(value: object) -> str | None:
    """A reported language tag; anything that cannot be one is ignored."""
    if isinstance(value, str) and 0 < len(value) <= MAX_LANGUAGE_CODE_LENGTH:
        return value
    return None


def parse_user_json(user_json: str) -> TmaUser:
    """Parse the ``user`` field of initData into a :class:`TmaUser`.

    Raises:
        TmaAuthError: with reason ``bad_user_json`` when the payload is not
            valid JSON or lacks a numeric ``id``.
    """
    try:
        raw = json.loads(user_json)
        return TmaUser(
            id=int(raw["id"]),
            first_name=str(raw.get("first_name", "")),
            last_name=raw.get("last_name"),
            username=raw.get("username"),
            photo_url=raw.get("photo_url"),
            is_premium=bool(raw.get("is_premium", False)),
            language_code=_language_code(raw.get("language_code")),
        )
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        raise TmaAuthError(REASON_BAD_USER_JSON) from None


def build_data_check_string(init_data: str) -> str:
    """Build the sorted ``key=value`` string (every field except ``hash``)."""
    pairs = parse_qs(init_data, keep_blank_values=True)
    return "\n".join(
        f"{key}={values[0]}" for key, values in sorted(pairs.items()) if key != "hash"
    )


def compute_signature(data_check_string: str, bot_token: str) -> str:
    """Compute the expected initData HMAC-SHA256 hex signature."""
    secret_key = hmac.new(
        _SECRET_KEY_PREFIX, bot_token.encode("utf-8"), hashlib.sha256
    ).digest()
    return hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def validate_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int,
    now: int | None = None,
) -> TmaUser:
    """Validate a raw initData string and return the embedded user.

    Steps: signature check (timing-safe, on bytes — a non-ASCII ``hash`` is
    simply a mismatch) → ``auth_date`` freshness (stale dates rejected, a
    future date only beyond :data:`FUTURE_SKEW_SECONDS` of clock skew) → user
    JSON parse. An empty ``bot_token`` never validates anything: the HMAC key
    would be public.

    Raises:
        TmaAuthError: with reason ``missing_fields`` | ``invalid_signature`` |
            ``expired`` | ``bad_user_json``. The message NEVER contains the
            raw initData or the bot token.
    """
    pairs = parse_qs(init_data, keep_blank_values=True)
    hash_value = pairs.get("hash", [None])[0]
    auth_date = pairs.get("auth_date", [None])[0]
    user_json = pairs.get("user", [None])[0]
    if not hash_value or not auth_date or not user_json:
        raise TmaAuthError(REASON_MISSING_FIELDS)

    if not bot_token:
        raise TmaAuthError(REASON_INVALID_SIGNATURE)
    computed = compute_signature(build_data_check_string(init_data), bot_token)
    if not hmac.compare_digest(
        computed.encode("utf-8"), hash_value.encode("utf-8", "surrogatepass")
    ):
        raise TmaAuthError(REASON_INVALID_SIGNATURE)

    try:
        auth_ts = int(auth_date)
    except ValueError:
        raise TmaAuthError(REASON_MISSING_FIELDS) from None

    current_ts = now if now is not None else int(time.time())
    too_new = auth_ts > current_ts + FUTURE_SKEW_SECONDS
    if too_new or current_ts - auth_ts > max_age_seconds:
        raise TmaAuthError(REASON_EXPIRED)

    return parse_user_json(user_json)
