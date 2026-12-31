"""Unit tests for the core's callback-data codecs (language picker)."""

import pytest

from app.core.callbacks import (
    decode_lang_force,
    decode_lang_pick,
    encode_lang_force,
    encode_lang_pick,
)

REQUEST_ID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"


def test_lang_pick_round_trip() -> None:
    data = encode_lang_pick(REQUEST_ID, "ru")
    assert data == f"lang:{REQUEST_ID}:ru"
    assert len(data.encode()) <= 64
    assert decode_lang_pick(data) == (REQUEST_ID, "ru")


def test_lang_pick_round_trip_uppercase_code() -> None:
    data = encode_lang_pick(REQUEST_ID.upper(), "DE")
    assert decode_lang_pick(data) == (REQUEST_ID.upper(), "DE")


def test_lang_force_round_trip() -> None:
    data = encode_lang_force(REQUEST_ID)
    assert data == f"langf:{REQUEST_ID}"
    assert len(data.encode()) <= 64
    assert decode_lang_force(data) == REQUEST_ID


@pytest.mark.parametrize(
    "data",
    [
        "",
        "lang:",
        f"lang:{REQUEST_ID}",
        f"lang:{REQUEST_ID}:",
        f"lang:{REQUEST_ID}:e",
        f"lang:{REQUEST_ID}:toolongcode",
        f"lang:{REQUEST_ID}:r1",
        "lang:nothex:ru",
        "lang:9b2f6c1e4a7d4f0e8c3b5a6d7e8f901:ru",
    ],
)
def test_decode_lang_pick_rejects_invalid_data(data: str) -> None:
    assert decode_lang_pick(data) is None


@pytest.mark.parametrize(
    "data",
    [
        "",
        "langf:",
        "langf:nothex",
        "langf:zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz",
        f"lang:{REQUEST_ID}:ru",
        f"cancel:{REQUEST_ID}",
    ],
)
def test_decode_lang_force_rejects_invalid_data(data: str) -> None:
    assert decode_lang_force(data) is None
