"""Unit tests for the pure Telegram initData validation."""

from __future__ import annotations

import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest

from app.core.errors import TmaAuthError
from app.core.tma_auth import (
    FUTURE_SKEW_SECONDS,
    MOCK_INITDATA_HASH,
    TmaUser,
    parse_user_json,
    validate_init_data,
)

BOT_TOKEN = "123456:ABC-DEF_test-token"
NOW = 1_700_000_000
MAX_AGE = 86_400

USER = {
    "id": 123456789,
    "first_name": "sil",
    "last_name": None,
    "username": "sil",
    "photo_url": None,
    "is_premium": False,
}


def _sign(fields: dict[str, str], bot_token: str) -> str:
    """Compute the expected initData hash with the documented algorithm."""
    dcs = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    return hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()


def _build_init_data(
    bot_token: str = BOT_TOKEN,
    user: dict | None = None,
    auth_date: int = NOW,
    extra: dict[str, str] | None = None,
) -> str:
    """Build a signed initData string (the known-vector construction)."""
    fields = {
        "auth_date": str(auth_date),
        "user": json.dumps(user if user is not None else USER, separators=(",", ":")),
    }
    if extra:
        fields.update(extra)
    signature = _sign(fields, bot_token)
    return urlencode({**fields, "hash": signature})


# ─── Known vector ────────────────────────────────────────────────────────────


def test_valid_init_data_returns_user() -> None:
    init_data = _build_init_data()

    user = validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert user == TmaUser(
        id=123456789,
        first_name="sil",
        last_name=None,
        username="sil",
        photo_url=None,
        is_premium=False,
    )


def test_valid_init_data_with_optional_fields() -> None:
    rich_user = {
        "id": 1,
        "first_name": "Ann",
        "last_name": "Lee",
        "username": "ann",
        "photo_url": "https://t.me/i/photo.jpg",
        "is_premium": True,
    }
    init_data = _build_init_data(user=rich_user, extra={"chat_instance": "abc"})

    user = validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert user.id == 1
    assert user.last_name == "Lee"
    assert user.photo_url == "https://t.me/i/photo.jpg"
    assert user.is_premium is True


# ─── Failure reasons ─────────────────────────────────────────────────────────


def test_missing_hash_raises_missing_fields() -> None:
    fields = {"auth_date": str(NOW), "user": json.dumps(USER)}
    init_data = urlencode(fields)

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "missing_fields"


def test_missing_user_raises_missing_fields() -> None:
    fields = {"auth_date": str(NOW)}
    init_data = urlencode({**fields, "hash": _sign(fields, BOT_TOKEN)})

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "missing_fields"


def test_tampered_hash_raises_invalid_signature() -> None:
    init_data = _build_init_data()
    tampered = init_data[:-4] + "0000"

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(tampered, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "invalid_signature"


def test_wrong_bot_token_raises_invalid_signature() -> None:
    init_data = _build_init_data()

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, "999999:other-token", MAX_AGE, now=NOW)

    assert excinfo.value.message == "invalid_signature"


def test_stale_auth_date_raises_expired() -> None:
    init_data = _build_init_data(auth_date=NOW - MAX_AGE - 1)

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "expired"


def test_future_auth_date_raises_expired() -> None:
    init_data = _build_init_data(auth_date=NOW + FUTURE_SKEW_SECONDS + 1)

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "expired"


def test_boundary_age_is_accepted() -> None:
    init_data = _build_init_data(auth_date=NOW - MAX_AGE)

    user = validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert user.id == 123456789


def test_bad_user_json_raises_bad_user_json() -> None:
    init_data = _build_init_data(user={"no_id": True})

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "bad_user_json"


def test_error_message_never_leaks_init_data() -> None:
    init_data = _build_init_data()

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data[:-2] + "zz", BOT_TOKEN, MAX_AGE, now=NOW)

    assert "user" not in excinfo.value.message
    assert BOT_TOKEN not in excinfo.value.message


# ─── Mock user parsing (dev mode) ────────────────────────────────────────────


def test_parse_user_json_round_trip() -> None:
    user = parse_user_json(json.dumps(USER))

    assert user == TmaUser(id=123456789, first_name="sil", username="sil")


def test_parse_user_json_rejects_garbage() -> None:
    with pytest.raises(TmaAuthError) as excinfo:
        parse_user_json("not-json")

    assert excinfo.value.message == "bad_user_json"


def test_mock_hash_constant_matches_sdk_documentation() -> None:
    assert MOCK_INITDATA_HASH == (
        "89d6079ad6762351f38c6dbbc41bb53048019256a9443988af7a48bcad16ba31"
    )


def test_small_clock_skew_into_the_future_is_accepted() -> None:
    init_data = _build_init_data(auth_date=NOW + FUTURE_SKEW_SECONDS)

    user = validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert user.id == 123456789


def test_non_ascii_hash_is_an_invalid_signature_not_a_crash() -> None:
    fields = {"auth_date": str(NOW), "user": json.dumps(USER)}
    init_data = urlencode(fields) + "&hash=%C3%A9" + "a" * 62

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(init_data, BOT_TOKEN, MAX_AGE, now=NOW)

    assert excinfo.value.message == "invalid_signature"


def test_empty_bot_token_never_validates() -> None:
    """With an empty token the HMAC key is public — a forged signature."""
    forged = _build_init_data(bot_token="")

    with pytest.raises(TmaAuthError) as excinfo:
        validate_init_data(forged, "", MAX_AGE, now=NOW)

    assert excinfo.value.message == "invalid_signature"
