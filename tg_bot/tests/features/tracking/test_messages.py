"""Unit tests for the tracking feature message templates."""

from app.features.tracking.messages import (
    msg_history_item,
    msg_no_requests,
    msg_request_detail,
    msg_status,
)


def test_msg_status_known_state() -> None:
    assert msg_status("processing_lyrics") == "📝 Processing lyrics"


def test_msg_status_unknown_state_falls_back() -> None:
    assert msg_status("mystery") == "ℹ️ Status: mystery"


def test_msg_history_item_with_date() -> None:
    text = msg_history_item(
        status="completed",
        artist_name="Radiohead",
        album_name="OK Computer",
        created_at="2026-02-03T10:15:00",
    )
    assert text == "✅ Radiohead — OK Computer (Feb 3, 2026)"


def test_msg_empty_states() -> None:
    assert msg_no_requests() == "📭 You have no requests yet."


def test_msg_request_detail_core_alone_ignores_module_fields() -> None:
    text = msg_request_detail(
        {
            "status": "waiting",
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "audio_quality": "FLAC 16/44.1",
            "module_field": "x",
        }
    )
    assert text.splitlines() == [
        "❔ <b>Radiohead — OK Computer</b>",
        "ℹ️ Status: waiting",
        "🎧 FLAC 16/44.1",
    ]


def test_msg_request_detail_track_request_uses_track_title() -> None:
    text = msg_request_detail(
        {
            "status": "completed",
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "track_title": "Airbag",
            "request_type": "track",
        }
    )
    assert "<b>Radiohead — Airbag</b>" in text


def test_msg_request_detail_renders_all_track_lyrics_statuses() -> None:
    text = msg_request_detail(
        {
            "status": "completed_partial",
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "tracks": [
                {"title": "Airbag", "lyrics_status": "translated"},
                {"title": "Karma Police", "lyrics_status": "pending"},
                {"title": "Fitter Happier", "lyrics_status": "not_found"},
                {"title": "Let Down", "lyrics_status": "failed"},
            ],
        }
    )
    assert text == (
        "✅ <b>Radiohead — OK Computer</b>\n"
        "✅ Completed (partial)\n"
        "\n"
        "✅ Airbag — translated\n"
        "⏳ Karma Police — pending\n"
        "🚫 Fitter Happier — no lyrics found\n"
        "⚠️ Let Down — failed"
    )


def test_msg_request_detail_instrumental_and_low_quality_tracks() -> None:
    text = msg_request_detail(
        {
            "status": "completed",
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "tracks": [
                {"title": "Airbag", "lyrics_status": "translated"},
                {
                    "title": "Subterranean Homesick Alien",
                    "lyrics_status": "instrumental",
                },
                {
                    "title": "Exit Music (For a Film)",
                    "lyrics_status": "translated_low_quality",
                },
            ],
        }
    )
    assert text == (
        "✅ <b>Radiohead — OK Computer</b>\n"
        "✅ Completed\n"
        "\n"
        "✅ Airbag — translated\n"
        "🎹 Subterranean Homesick Alien — instrumental\n"
        "⚠️ Exit Music (For a Film) — translated (partial)"
    )


def test_msg_request_detail_instrumental_track_is_not_a_warning() -> None:
    text = msg_request_detail(
        {
            "status": "completed",
            "artist_name": "Aphex Twin",
            "album_name": "Selected Ambient Works",
            "tracks": [
                {"title": "Xtal", "lyrics_status": "instrumental"},
            ],
        }
    )
    assert "🎹 Xtal — instrumental" in text
    assert "no lyrics found" not in text
    assert "🚫" not in text


def test_msg_request_detail_untranslated_track() -> None:
    text = msg_request_detail(
        {
            "status": "completed",
            "artist_name": "Radiohead",
            "album_name": "OK Computer",
            "tracks": [{"title": "Airbag", "lyrics_status": "untranslated"}],
        }
    )
    assert "🌐 Airbag — not translated" in text


def test_msg_request_detail_missing_lyrics_status_defaults_to_pending() -> None:
    text = msg_request_detail(
        {
            "status": "processing_lyrics",
            "artist_name": "A",
            "album_name": "B",
            "tracks": [{"title": "Track"}],
        }
    )
    assert "⏳ Track — pending" in text


def test_msg_request_detail_unknown_track_status_falls_back() -> None:
    text = msg_request_detail(
        {
            "status": "completed",
            "artist_name": "A",
            "album_name": "B",
            "tracks": [{"title": "Track", "lyrics_status": "brand_new"}],
        }
    )
    assert "⬜ Track — brand_new" in text


def test_msg_request_detail_escapes_html() -> None:
    text = msg_request_detail(
        {
            "status": "failed",
            "artist_name": "AC/DC",
            "album_name": "<Back In Black>",
            "error": "boom <i>",
            "tracks": [{"title": "Hail to the <Thief>", "lyrics_status": "failed"}],
        }
    )
    assert "&lt;Back In Black&gt;" in text
    assert "<Back In Black>" not in text
    assert "⚠️ boom &lt;i&gt;" in text
    assert "⚠️ boom <i>" not in text
    assert "Hail to the &lt;Thief&gt;" in text
    assert "Hail to the <Thief>" not in text


def test_msg_request_detail_explains_a_failure_by_its_code() -> None:
    row = {"status": "failed", "artist_name": "A", "error": "KeyError: x"}

    assert "⚠️ KeyError: x" in msg_request_detail(row)
    assert "⚠️ Something went wrong" in msg_request_detail(
        {**row, "error_code": "unexpected"}
    )
