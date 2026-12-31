"""Every notification and every `/settings` screen of the core, in every language."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from tests.rendering import (
    COUNTS,
    ID,
    LOCALES,
    NAMES,
    check_html,
    complete_texts,
    labels,
)

from app.core import messages as shared
from app.core.keyboards import build_retry_keyboard
from app.core.languages import LYRICS_LANGUAGES
from app.core.telegram_profile import COMMANDS
from app.core.texts import plain, t
from app.features.artists import messages as artists
from app.features.artists.keyboards import build_artist_keyboard
from app.features.caches import messages as caches
from app.features.devices import messages as devices
from app.features.launch import messages as launch
from app.features.launch.keyboards import build_launch_keyboard
from app.features.library.messages import msg_scan_started, msg_stats
from app.features.lyrics import messages as lyrics
from app.features.monitoring import messages as monitoring
from app.features.retranslate import messages as retranslate
from app.features.retranslate.keyboards import build_language_picker
from app.features.server_settings import limits as server_limits
from app.features.server_settings import screens as server_screens
from app.features.settings import keyboards, messages
from app.features.silence.messages import msg_trimmed, silence_keyboard
from app.features.tracking import deletion
from app.features.tracking import messages as tracking
from app.internal_api.keyboards import build_artist_button, build_translate_keyboard
from app.internal_api.messages import notification_kinds

_CYRILLIC = re.compile("[а-яё]", re.IGNORECASE)


@pytest.fixture(params=LOCALES)
def language(request: pytest.FixtureRequest) -> Iterator[str]:
    """One language after another; a text that is missing in it fails the test."""
    with complete_texts(request.param):
        yield request.param


def _payloads() -> dict[str, list[dict[str, Any]]]:
    failures = [
        {"stage": "importing", "error": "<class 'OSError'> " + "x" * 600},
        {"error_code": "rate_limited", "error_params": {"seconds": 5}},
        {},
    ]
    runs = [
        {
            **NAMES,
            "total_tracks": count,
            "translated_tracks": translated,
            "synced_tracks": synced,
            "plain_tracks": count,
            "instrumental_tracks": count,
            "not_found_tracks": count,
            "failed_tracks": count,
            "low_quality_tracks": partial,
            "missing_tracks": count,
            "untranslated_tracks": count,
            "retranslate": retranslated,
            "estimate": {
                "calls": 1.0,
                "tokens": 2000.0,
                "cost_usd": 0.004 if synced else None,
            },
            "audio_quality": quality,
            "lossy": quality != "FLAC",
        }
        for count in COUNTS
        for translated, synced, partial, retranslated, quality in (
            (count, count, count, True, "FLAC"),
            (1, 0, 0, False, "MP3 320"),
            (0, count, 0, False, None),
        )
    ]
    albums = [NAMES, {"artist_name": None, "album_name": None}]
    return {
        "lyrics_started": [{**NAMES, "total_tracks": n} for n in COUNTS] + [{}],
        "lyrics_completed": [*runs, {}],
        "lyrics_track_retried": [
            {**NAMES, "track_number": 1234, "lyrics_status": status}
            for status in (*tracking._TRACK_STATUS_EMOJI, None)
        ],
        "request_failed": failures,
        "library_scan_completed": [
            {"registered": n, "settling": n, "albums": albums} for n in COUNTS
        ],
        "disk_low": [{"free_bytes": 5_368_709_120, "total_bytes": 2_000_398_934_016}],
        "llm_budget": [
            {"percent": percent, "spent_usd": 1.234, "budget_usd": 1.5}
            for percent in (80, 100)
        ],
        "service_degraded": [
            {
                "check": "offsite",
                "label": label,
                "extension": None,
                "code": code,
                "params": {},
            }
            for label, code in ((None, "offsite_failed"), ("A <b>", "no_answer"))
        ],
        "service_recovered": [
            {"check": "lyrics", "label": None, "extension": None, "minutes": 1234}
        ],
        "weekly_album": [
            {
                "artist_name": "A <b>",
                "album_name": "B & C",
                "year": year,
                "album_id": "1",
            }
            for year in (1987, None)
        ],
        "device_signed_in": [
            {"device_id": ID, "name": "Firefox <b>", "address": address}
            for address in ("192.0.2.1", None)
        ],
        "device_codes_guessed": [{"attempts": 100}],
        "extension_job_finished": [
            {"title": "A <b>", "state": state, "message": text, "error_code": code}
            for state, text, code in (
                ("done", "<i>1 & 2\n3", None),
                ("done", "&" * 3500, None),
                ("done", None, None),
                ("failed", "x < y", "extension_refused"),
                ("failed", None, "extension_timeout"),
            )
        ],
        "night_summary": [
            {
                "messages": [
                    {
                        "type": "weekly_album",
                        "payload": {
                            "artist_name": "A <b>",
                            "album_name": "B & C",
                            "year": None,
                            "album_id": "1",
                        },
                    },
                    {
                        "type": "request_failed",
                        "payload": {**NAMES, "error_code": "too_many_requests"},
                    },
                    {"type": "of a module that is gone", "payload": {}},
                ],
                "more": more,
            }
            for more in COUNTS
        ],
        "inbox_import_completed": [
            {
                "stopped": stopped,
                "albums": n + 2,
                "singles": 1,
                "tracks": n,
                "present": n,
                "left": n,
                "names": [{"artist_name": "A <b>", "album_name": "B & C"}],
            }
            for n in COUNTS
            for stopped in (None, "cancelled", "disk_full", "failed")
        ],
        "silence_found": [
            {
                "artist_name": "A <b>",
                "album_name": None,
                "count": 1 + n,
                "tracks": [{"title": "B & C", "leading_ms": 6000, "trailing_ms": 9000}],
            }
            for n in COUNTS
        ],
        "library_scan_finished": [{"registered": n, "failed": n} for n in COUNTS],
    }


def test_the_payloads_cover_every_notification() -> None:
    assert _payloads().keys() == notification_kinds().keys()


@pytest.mark.usefixtures("language")
@pytest.mark.parametrize("kind", _payloads())
def test_notifications(kind: str) -> None:
    for payload in _payloads()[kind]:
        check_html(notification_kinds()[kind].render(payload))


_DEVICES = [
    {"id": ID, "name": "A <b> " * 9, "last_seen_at": "2026-12-30T10:00:00+00:00"}
]


def _settings() -> list[dict[str, Any]]:
    return [
        {
            "values": {
                "translation": translation,
                "target_language": "de",
                "lyrics_mode": mode,
                "cjk_romanize": romanize,
                "theme": theme,
                "weekly_album": romanize,
                "notify_scans": romanize,
                "quiet_hours": "off" if romanize else "21-06",
            },
            "defaults": {
                "translation": "auto",
                "cjk_romanize": False,
                "weekly_album": True,
            },
            "customized": customized,
            "locked": locked,
        }
        for translation, mode, romanize, theme, customized, locked in (
            ("auto", "translated", False, "system", [], {}),
            ("manual", "bilingual", True, "light", ["theme"], {}),
            ("off", "bilingual", True, "dark", [], {"translation": "x"}),
            ("off", "translated", False, "dark", [], _LOCKED),
        )
    ]


@pytest.mark.usefixtures("language")
def test_server_screens() -> None:
    for on, language in ((True, ""), (False, "de")):
        values = {
            "lyrics_translation_enabled": on,
            "lyrics_target_language": language,
            "lyrics_mode": "bilingual" if on else "translated",
            "lyrics_cjk_romanize": on,
            "interface_default_language": "pt-BR",
            "user_max_llm_tokens_per_day": 1_000_000 if on else 0,
            "llm_daily_budget_usd": 1_000 if on else 0.5,
        }
        settings = {"values": values, "defaults": values, "customized": []}
        for text, keyboard in (
            server_screens.main_screen(settings),
            server_screens.language_screen(settings, 1),
            server_screens.interface_screen(settings, 1),
            server_limits.limits_screen(settings),
            *(
                server_limits.limit_screen(settings, key)
                for key in server_limits.LIMITS
            ),
        ):
            check_html(text)
            assert all(0 < len(label) <= 32 for label in labels(keyboard))


_LOCKED = {"translation": "translation_disabled"}


@pytest.mark.usefixtures("language")
def test_settings_screens() -> None:
    for settings in _settings():
        check_html(messages.msg_settings(settings))
        for build in (
            keyboards.build_settings_main,
            keyboards.build_language_menu,
            keyboards.build_messages_menu,
            keyboards.build_mode_menu,
            keyboards.build_interface_menu,
        ):
            # "• " marks the current value
            assert all(0 < len(text) <= 32 for text in labels(build(settings)))
    for text in (
        messages.msg_settings_language_menu(),
        messages.msg_settings_messages_menu(),
        messages.msg_settings_mode_menu(),
        messages.msg_settings_interface_menu(),
        shared.t("settings-interface-machine"),
        messages.msg_settings_language_usage(),
    ):
        check_html(text)


@pytest.mark.usefixtures("language")
def test_answers_of_commands() -> None:
    tracks = [
        {"title": title, "lyrics_status": status}
        for title in ("<Untitled>", None)
        for status in tracking._TRACK_STATUS_EMOJI
    ]
    for status in (*tracking.status_texts(), "mystery <"):
        request = {**NAMES, "status": status, "tracks": tracks, "error": "<x>"}
        check_html(tracking.msg_request_detail(request))
        check_html(
            tracking.msg_history_item(status, "A&B", None, "2026-12-01T10:00:00")
        )
    items = [{**NAMES, "status": "failed", "request_type": "track"}] * 10
    preview = {
        "items": [{"kind": "album", "artist": "A&B", "title": "<x>", "tracks": 3}],
        "tracks": 1234,
        "free_bytes": 1_288_490_188,
        "shared_bytes": 5,
        "unknown_tracks": 2,
        "requested_by_others": True,
    }
    for keyboard in (
        deletion.question_keyboard(ID),
        devices.devices_keyboard(_DEVICES),
        devices.end_keyboard(ID),
        devices.signed_in_keyboard(ID, {"device_id": ID}),
    ):
        assert all(len(text) <= 32 for text in labels(keyboard))
    for text in (
        tracking.msg_history(items, "r&b <x>", 2, 1234),
        tracking.msg_history([], "r&b"),
        shared.t("retry-started"),
        shared.msg_start(),
        shared.msg_help(),
        shared.msg_unknown_message(),
        shared.msg_backend_down(),
        shared.msg_unexpected_error(),
        launch.msg_library_open(),
        launch.msg_mini_app_not_configured(),
        deletion.msg_question(preview),
        deletion.msg_question({}),
        deletion.msg_deleted({**preview, "failed": ["<x>"] * 9}),
        caches.msg_choose(),
        *(caches.msg_cleared(n) for n in COUNTS),
        msg_scan_started(),
        devices.msg_devices([]),
        devices.msg_devices(_DEVICES),
        devices.msg_code("ABCD-EFGH", "https://m.example/app"),
        devices.msg_end_question("A <b>"),
        shared.t("device-ended", name="A <b>"),
        shared.t("device-code-gone"),
        shared.t("devices-private"),
        tracking.msg_status_usage(),
        tracking.msg_no_requests(),
        retranslate.msg_language_picker(),
        lyrics.msg_lyrics_usage(),
        lyrics.msg_retrylyrics_usage(),
        lyrics.msg_retrylyrics_started(ID, 3),
        lyrics.msg_lyrics_preview(None, 1, "failed", None, "<a> & b", True),
        retranslate.msg_retranslate_usage(),
        *(retranslate.msg_retranslate_started(ID, n, n) for n in COUNTS),
    ):
        check_html(text)


def _artists() -> list[dict[str, Any]]:
    biography = {
        "text": "A <band> & more. " * 60,
        "language": "en",
        "url": "https://en.wikipedia.org/wiki/R&B",
        "license": "CC BY-SA 4.0",
    }
    similar = [{"name": "Simon & <G>", "mbid": ID, "library_id": "x"}]
    return [
        {
            "name": NAMES["artist_name"],
            "library_id": "x" if count else None,
            "albums_in_library": count,
            "genres": ["r&b"] if count else [],
            "biography": biography if count else None,
            "similar": similar if count else [],
        }
        for count in COUNTS
    ]


@pytest.mark.usefixtures("language")
def test_artist_cards() -> None:
    for profile in _artists():
        check_html(artists.msg_artist(profile))
        keyboard = build_artist_keyboard(profile, "https://music.example")
        if keyboard is not None:
            assert all(0 < len(text) <= 30 for text in labels(keyboard))
    check_html(artists.msg_looking_up())
    check_html(artists.msg_artist_usage())
    assert 0 < len(build_artist_button(ID).text) <= 30


@pytest.mark.usefixtures("language")
def test_library_statistics() -> None:
    for count in COUNTS:
        stats = {
            **dict.fromkeys(("artists", "albums", "tracks", "size_bytes"), count),
            "lyrics": {"translated": count, "synced": count},
            "genres": [{"name": "R&B <3"}],
        }
        check_html(msg_stats(stats))
    check_html(msg_stats(dict.fromkeys((*stats, "genres"))))


def _uses(count: int, cost: float | None) -> dict[str, Any]:
    use = {"calls": count, "tokens": count, "cost_usd": cost}
    return dict.fromkeys(("today", "week", "month"), use)


@pytest.mark.usefixtures("language")
def test_the_answers_of_monitoring() -> None:
    for count, cost in ((0, None), (1, 0.001), (1234, None), (21, 12.5)):
        own = _uses(count, cost)
        rows = [{"name": "A <b>", "use": own["month"]}] * 7
        server = {
            **own,
            "budget_usd": cost,
            "spent_today_usd": cost,
            "paused": bool(cost),
            "people": rows,
            "extensions": rows[:1],
            "models": [],
        }
        for text in (
            monitoring.msg_cost({"own": own, "server": None}),
            monitoring.msg_cost({"own": own, "server": server}),
        ):
            check_html(text)
    names = ["bot", "database", "translation", "lyrics", "disk", "backups", "offsite"]
    states = [("ok", None), ("off", None), ("failed", "no_answer"), ("warning", "x")]
    items = [
        {"name": name, "label": None, "extension": None, "state": state, "code": code}
        for name in names
        for state, code in states
    ]
    text = monitoring.msg_checks({"problems": 3, "items": items})
    check_html(text)
    # every name of the core has a text
    assert not any(f" {name}" in text.split("\n") for name in names)
    check_html(monitoring.msg_checks({"problems": 0, "items": []}))
    coverage = dict.fromkeys(
        ("synced", "plain", "instrumental", "missing", "translated"), 1
    )
    providers = [{"name": "x", "label": "A <b>", "tracks": 3}]
    for tracks in (0, 1234):
        check_html(
            monitoring.msg_coverage(
                {"tracks": tracks, **coverage, "providers": providers}
            )
        )


def _picker(page: int) -> Any:
    return build_language_picker(ID, {}, page)


@pytest.mark.usefixtures("language")
def test_buttons_and_alerts() -> None:
    texts = [
        *labels(build_launch_keyboard("https://music.example")),
        *(text for page in (1, 2, 3) for text in labels(_picker(page))),
        *labels(build_retry_keyboard(ID)),
        *(text for n in COUNTS for text in labels(build_translate_keyboard(ID, n))),
    ]
    assert all(0 < len(text) <= 30 for text in texts)
    # two pages of eight and one language more; the pager and the force button
    assert sum(len(labels(_picker(page))) for page in (1, 2, 3)) == (
        len(LYRICS_LANGUAGES) + 4 + 3
    )
    for text in (
        shared.alert_invalid_selection(),
        shared.alert_something_wrong(),
        messages.msg_settings_saved(),
    ):
        assert 0 < len(text) <= shared.ALERT_TEXT_LIMIT


@pytest.mark.usefixtures("language")
def test_command_descriptions() -> None:
    descriptions = [shared.plain(message_id) for message_id in COMMANDS.values()]
    assert all(0 < len(text) <= 64 for text in descriptions)
    assert not any(re.search("&[a-z]+;", text) for text in descriptions)
    assert 0 < len(shared.plain("bot-description")) <= 512
    assert 0 < len(shared.plain("bot-short-description")) <= 120


def test_the_russian_plurals(locale: Callable[[str], None]) -> None:
    locale("ru")
    render = notification_kinds()["library_scan_completed"].render
    first = {n: render({"registered": n}).split("\n")[0] for n in (1, 3, 11, 21)}
    assert first == {
        1: "📚 Сканирование библиотеки: добавлена 1 новая папка.",
        3: "📚 Сканирование библиотеки: добавлены 3 новые папки.",
        11: "📚 Сканирование библиотеки: добавлено 11 новых папок.",
        21: "📚 Сканирование библиотеки: добавлена 21 новая папка.",
    }


def test_a_russian_summary(locale: Callable[[str], None]) -> None:
    locale("ru")
    text = notification_kinds()["lyrics_completed"].render(
        {
            "artist_name": "Кино",
            "album_name": "Группа крови",
            "total_tracks": 11,
            "translated_tracks": 11,
            "synced_tracks": 11,
            "lossy": True,
        }
    )
    assert text == (
        "✅ <b>Кино — Группа крови</b>: сохранено 11 треков "
        "(синхронизированный текст, с переводом)\n⚠️ Формат с потерями"
    )
    assert _CYRILLIC.search(messages.msg_settings(_settings()[0]))


@pytest.mark.usefixtures("language")
def test_long_silence() -> None:
    check_html(msg_trimmed({"removed_ms": 72_000, "failed": ["A <b>", "B & C"]}))
    check_html(t("silence-left"))
    assert 0 < len(plain("silence-working")) <= 200
    assert all(0 < len(text) <= 32 for text in labels(silence_keyboard(ID)))
