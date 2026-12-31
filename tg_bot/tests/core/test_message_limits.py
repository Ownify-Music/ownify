"""Escaping and Telegram length limits of bot message templates."""

from __future__ import annotations

from app.core.messages import (
    ALERT_TEXT_LIMIT,
    MESSAGE_TEXT_LIMIT,
    alert_text,
    fit_message,
    shorten,
)
from app.features.tracking.messages import msg_request_detail
from app.internal_api.messages import msg_request_failed


def test_shorten_keeps_short_values_and_marks_cut_ones() -> None:
    assert shorten("abc", 10) == "abc"
    assert shorten(None, 10) == ""
    cut = shorten("x" * 50, 10)
    assert len(cut) == 10
    assert cut.endswith("…")


def test_fit_message_keeps_short_text_untouched() -> None:
    assert fit_message("one\ntwo") == "one\ntwo"


def test_fit_message_cuts_whole_lines() -> None:
    text = "\n".join(f"<b>line {i}</b>" for i in range(1000))

    fitted = fit_message(text)

    assert len(fitted) <= MESSAGE_TEXT_LIMIT
    assert fitted.endswith("\n…")
    for line in fitted.split("\n")[:-1]:
        assert line.startswith("<b>") and line.endswith("</b>")


def test_request_failed_shortens_a_huge_error() -> None:
    text = msg_request_failed("importing", "<html>" + "x" * 10000)
    assert len(text) < 700
    assert "&lt;html&gt;" in text


def test_request_detail_with_many_tracks_fits_one_message() -> None:
    request = {
        "status": "completed",
        "artist_name": "Various",
        "album_name": "Box Set",
        "error": "y" * 5000,
        "tracks": [
            {"title": f"Track {i} " + "z" * 40, "lyrics_status": "translated"}
            for i in range(300)
        ],
    }

    text = msg_request_detail(request)

    assert len(text) <= MESSAGE_TEXT_LIMIT
    assert text.endswith("…")


def test_alert_text_is_plain_and_short() -> None:
    assert alert_text("⚠️ <b>A &amp; B</b> &lt;3") == "⚠️ A & B <3"
    assert len(alert_text("x" * 1000)) == ALERT_TEXT_LIMIT
