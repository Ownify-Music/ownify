"""Unit tests for user-facing message templates."""

import logging
from typing import Any

import httpx
import pytest
from tests.refusals import (
    CRASHED,
    CRASHED_TEXT,
    NOT_YOURS,
    NOT_YOURS_TEXT,
    RATE_LIMITED,
    RATE_LIMITED_TEXT,
    RUNNING,
    RUNNING_TEXT,
    refused,
)

from app.core.backend_client import BackendClient, BackendError
from app.core.messages import failure_text, render_backend_error
from app.core.texts import use_locale
from app.features.retranslate.messages import (
    msg_retranslate_started,
    msg_retranslate_usage,
)
from app.internal_api.messages import core_kinds, render_lyrics_completed


def _lyrics_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "artist_name": "Radiohead",
        "album_name": "OK Computer",
        "translated_tracks": 12,
        "total_tracks": 12,
        "not_found_tracks": 0,
        "failed_tracks": 0,
        "synced_tracks": 12,
        "plain_tracks": 0,
        "retranslate": False,
    }
    payload.update(overrides)
    return payload


class TestLyricsCompleted:
    def test_all_synced(self) -> None:
        text = render_lyrics_completed(_lyrics_payload())
        assert (
            text
            == "✅ <b>Radiohead — OK Computer</b>: 12 tracks saved (synced lyrics, translated)"
        )

    def test_mixed_synced_and_plain(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(synced_tracks=10, plain_tracks=2)
        )
        assert "12 tracks saved (10 synced, 2 unsynced, translated)" in text
        assert "(synced lyrics)" not in text
        assert "(unsynced lyrics)" not in text

    def test_all_plain(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(
                translated_tracks=8,
                total_tracks=8,
                synced_tracks=0,
                plain_tracks=8,
            )
        )
        assert "8 tracks saved (unsynced lyrics, translated)" in text

    def test_retranslate_prefix(self) -> None:
        text = render_lyrics_completed(_lyrics_payload(retranslate=True))
        assert text.startswith("🔄 Re-translation complete.\n")
        assert "12 tracks saved (synced lyrics, translated)" in text

    def test_retranslate_false_has_no_prefix(self) -> None:
        text = render_lyrics_completed(_lyrics_payload(retranslate=False))
        assert not text.startswith("🔄")

    def test_missing_phase1_fields_forward_compat(self) -> None:
        text = render_lyrics_completed(
            {
                "artist_name": "X",
                "album_name": "Y",
                "translated_tracks": 3,
                "total_tracks": 3,
                "not_found_tracks": 0,
                "failed_tracks": 0,
            }
        )
        assert "3 tracks saved (synced lyrics, translated)" in text
        assert not text.startswith("🔄")

    def test_string_retranslate_flag(self) -> None:
        text = render_lyrics_completed(_lyrics_payload(retranslate="true"))
        assert text.startswith("🔄")

    def test_non_bool_retranslate_flag(self) -> None:
        text = render_lyrics_completed(_lyrics_payload(retranslate=0))
        assert not text.startswith("🔄")

    def test_warning_both_counts(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(
                translated_tracks=12,
                total_tracks=14,
                not_found_tracks=1,
                failed_tracks=1,
            )
        )
        assert "⚠️ 1 without lyrics, 1 failed" in text

    def test_warning_only_not_found(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(
                translated_tracks=11,
                total_tracks=12,
                not_found_tracks=1,
                synced_tracks=11,
            )
        )
        assert "⚠️ 1 without lyrics, 0 failed" in text

    def test_warning_only_failed(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(
                translated_tracks=11,
                total_tracks=12,
                failed_tracks=1,
                synced_tracks=11,
            )
        )
        assert "⚠️ 0 without lyrics, 1 failed" in text

    def test_no_warning_when_clean(self) -> None:
        text = render_lyrics_completed(_lyrics_payload())
        assert "⚠️" not in text

    def test_html_escaping(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(artist_name="A&B", album_name="<i>")
        )
        assert "A&amp;B" in text
        assert "&lt;i&gt;" in text
        assert "<i>" not in text

    def test_retranslate_mixed_with_warning_line_order(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(
                translated_tracks=9,
                total_tracks=12,
                synced_tracks=7,
                plain_tracks=2,
                not_found_tracks=2,
                failed_tracks=1,
                retranslate=True,
            )
        )
        lines = text.split("\n")
        assert lines[0] == "🔄 Re-translation complete."
        assert (
            lines[1]
            == "✅ <b>Radiohead — OK Computer</b>: 12 tracks saved (7 synced, 2 unsynced, 9 translated)"
        )
        assert lines[2] == "⚠️ 2 without lyrics, 1 failed"


class TestRetranslateTemplates:
    def test_usage(self) -> None:
        text = msg_retranslate_usage()
        assert text.startswith("Usage:")
        assert "/retranslate 9b2f6c1e..." in text
        assert "/retranslate 9b2f6c1e... force" in text
        assert "/retranslate 9b2f6c1e... lang:en" in text
        assert "/retranslate 9b2f6c1e... force lang:en" in text

    def test_started(self) -> None:
        text = msg_retranslate_started("abc123", reprocessed=4, skipped=2)
        assert text.startswith("🔄 Re-translation started for <code>abc123</code>")
        assert "4 tracks queued (2 already up to date)" in text
        assert "I'll notify you when it's done." in text

    def test_started_escapes_request_id(self) -> None:
        text = msg_retranslate_started("<b>", reprocessed=1, skipped=0)
        assert "&lt;b&gt;" in text
        assert "<b>" not in text


class TestRendererDispatch:
    def test_the_core_delivers_its_own_types(self) -> None:
        assert set(core_kinds()) == {
            "inbox_import_completed",
            "silence_found",
            "library_scan_completed",
            "library_scan_finished",
            "lyrics_started",
            "lyrics_completed",
            "lyrics_track_retried",
            "request_failed",
            "weekly_album",
            "disk_low",
            "llm_budget",
            "service_degraded",
            "service_recovered",
            "device_signed_in",
            "device_codes_guessed",
            "extension_job_finished",
        }

    def test_request_failed(self) -> None:
        from app.internal_api.messages import render_request_failed

        text = render_request_failed({"stage": "lyrics", "error": "boom"})
        assert text == "❌ Request failed at <i>lyrics</i>: boom"


def test_request_failed_shows_the_text_of_its_code() -> None:
    from app.internal_api.messages import render_request_failed

    failed = {"stage": "lyrics", "error": "KeyError", "error_code": "unexpected"}

    assert render_request_failed(failed) == (
        "❌ Something went wrong. The details are in the server log."
    )


@pytest.mark.parametrize(
    ("exc", "text"),
    [
        (NOT_YOURS, NOT_YOURS_TEXT),
        (RUNNING, RUNNING_TEXT),
        (RATE_LIMITED, RATE_LIMITED_TEXT),
        (refused(418, "from_the_future"), "⚠️ That did not work: internal wording"),
        (CRASHED, CRASHED_TEXT),
    ],
)
def test_a_refusal_shows_the_text_of_its_code(exc: BackendError, text: str) -> None:
    assert render_backend_error(exc) == text


def test_a_refusal_is_told_in_the_users_language() -> None:
    with use_locale("ru"):
        assert render_backend_error(RATE_LIMITED) == (
            "⚠️ Слишком много запросов: повторите через 5 секунд"
        )


def test_a_wrong_internal_token_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR, logger="app.core.messages"):
        render_backend_error(refused(401, "auth_invalid"))

    assert any("internal wording" in record.message for record in caplog.records)


def test_a_failure_without_a_code_shows_its_message_cut() -> None:
    assert failure_text({"error": "<b>" + "x" * 50}, 10) == "&lt;b&gt;xxxxxx…"
    assert failure_text({}, 10) == "Unknown e…"
    assert failure_text({"error": "x", "error_code": "no_tracks"}, 3) == (
        "This request has no tracks in the library"
    )


class TestLyricsCompletedMissingTracks:
    def test_missing_tracks_line(self) -> None:
        text = render_lyrics_completed(
            _lyrics_payload(translated_tracks=10, total_tracks=10, missing_tracks=2)
        )
        assert "10 tracks saved" in text
        assert text.endswith("\n⚠️ 2 album tracks missing")

    def test_no_line_without_missing_tracks(self) -> None:
        text = render_lyrics_completed(_lyrics_payload(missing_tracks=0))
        assert "missing" not in text


def test_esc_keeps_zero_and_renders_none_as_empty() -> None:
    from app.core.messages import esc

    assert esc(0) == "0"
    assert esc(None) == ""
    assert esc("<b>") == "&lt;b&gt;"


def test_start_and_help_describe_the_library() -> None:
    from app.core.messages import msg_help, msg_start

    assert "music library" in msg_start()
    assert "library folder" in msg_help()
    assert "/cancel" not in msg_help()


def test_unknown_message_points_to_help() -> None:
    from app.core.messages import msg_unknown_message

    assert "/help" in msg_unknown_message()


def test_library_scan_finished_names_the_failures() -> None:
    from app.internal_api.messages import render_library_scan_finished

    ok = render_library_scan_finished({"registered": 6, "failed": 0})
    with_failures = render_library_scan_finished({"registered": 6, "failed": 2})

    assert ok == "✅ Library scan finished: 6 folders ready — lyrics and loudness done."
    assert with_failures.endswith("⚠️ 2 of them failed — see /history.")


def test_a_track_card_names_the_track() -> None:
    from app.internal_api.messages import render_lyrics_completed

    text = render_lyrics_completed(
        {
            "artist_name": "A",
            "album_name": "Album",
            "track_title": "Song",
            "total_tracks": 1,
            "translated_tracks": 0,
            "untranslated_tracks": 1,
        }
    )

    assert text.startswith("✅ <b>A — Song</b>: 1 track saved (synced lyrics)")


async def test_the_client_reads_code_and_params_of_a_refusal() -> None:
    answers = [
        httpx.Response(
            409,
            json={"detail": "x", "code": "wrong_state", "params": {"status": "queued"}},
        ),
        httpx.Response(422, json={"detail": [{"loc": []}], "code": "invalid_request"}),
        httpx.Response(502, text="Bad Gateway"),
    ]
    client = BackendClient("http://backend", "t")
    client._client = httpx.AsyncClient(
        base_url="http://backend",
        transport=httpx.MockTransport(lambda _request: answers.pop(0)),
    )

    raised = []
    for _ in range(3):
        with pytest.raises(BackendError) as error:
            await client.call("GET", "/x")
        raised.append((error.value.code, error.value.params))

    assert raised == [
        ("wrong_state", {"status": "queued"}),
        ("invalid_request", {}),
        (None, {}),
    ]
