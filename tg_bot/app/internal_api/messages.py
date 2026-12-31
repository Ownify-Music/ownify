"""Notification message templates and renderers for backend push notifications.

The core's types (:func:`core_kinds`) are about lyrics runs, failed requests,
scans and imports of files, the album of the week, the state of the server and
the jobs of module containers. An extension's types come from its
``add_notification_handler`` (:func:`notification_kinds`).
"""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.formatting import file_size, money, number
from app.core.keyboards import (
    build_library_button,
    build_page_button,
    build_retry_keyboard,
)
from app.core.messages import (
    card_subject,
    check_name,
    esc,
    failure_text,
    lyrics_status_label,
    msg_estimate,
    msg_quality_line,
    name_or_unknown,
    shorten,
)
from app.core.problems import problem_text
from app.core.texts import Html, plain, t
from app.extensions.registry import BotRegistry, ExtensionError
from app.features.devices.messages import (
    msg_guessed,
    msg_signed_in,
    signed_in_keyboard,
)
from app.features.silence.messages import render_silence_found, silence_keyboard
from app.internal_api.kinds import Keyboard, NotificationKind

#: Per-track lyrics status -> emoji used in single-track retry notifications.
_LYRICS_STATUS_EMOJI: dict[str, str] = {
    "translated": "✅",
    "translated_low_quality": "⚠️",
    "failed": "❌",
    "not_found": "🔍",
    "instrumental": "🎹",
    "untranslated": "🌐",
}

_UNKNOWN_STATUS_EMOJI = "❔"

#: Longest error text (characters, before escaping) put into one line.
ERROR_TEXT_LIMIT = 500

NIGHT_SUMMARY = "night_summary"

#: Room for the text of a module's container in one message, as HTML.
REMOTE_TEXT_LIMIT = 3800


def to_int(value: Any) -> int:
    """Coerce a payload counter to a non-negative int, defaulting to 0."""
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError):
        return 0


def to_bool(value: Any) -> bool:
    """Coerce a payload flag to a bool, accepting booleans and common strings."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _lyrics_status_emoji(status: Any) -> str:
    """Map a per-track lyrics status code to its notification emoji."""
    return _LYRICS_STATUS_EMOJI.get(str(status or ""), _UNKNOWN_STATUS_EMOJI)


def msg_lyrics_started(artist_name: str, album_name: str, total_tracks: int) -> str:
    """Render the lyrics_started notification line."""
    return t("lyrics-started", artist=artist_name, title=album_name, count=total_tracks)


def _lyrics_details(
    synced: int, unsynced: int, instrumental: int, translated: int, total: int
) -> Html:
    """What the files of a run contain: "synced lyrics, 2 instrumental, translated"."""
    if unsynced > 0 and synced > 0:
        parts = [t("lyrics-kind-mixed", synced=synced, plain=unsynced)]
    elif unsynced > 0:
        parts = [t("lyrics-kind-plain")]
    else:
        parts = [t("lyrics-kind-synced")]
    if instrumental > 0:
        parts.append(t("lyrics-count-instrumental", count=instrumental))
    if translated > 0 and translated == total:
        parts.append(t("lyrics-all-translated"))
    elif translated > 0:
        parts.append(t("lyrics-count-translated", count=translated))
    return Html(t("list-separator").join(parts))


def msg_lyrics_completed(
    artist_name: str,
    album_name: str,
    translated: int,
    total: int,
    not_found: int = 0,
    failed: int = 0,
    synced: int = 0,
    plain: int = 0,
    instrumental: int = 0,
    low_quality: int = 0,
    retranslate: bool = False,
    missing: int = 0,
    untranslated: int = 0,
    estimate: Mapping[str, Any] | None = None,
    extra_lines: Iterable[str] = (),
) -> str:
    """Render the lyrics-completion summary line.

    The headline counts the saved files (``total``); how many of them got a
    translation is part of the lyrics description, so a run without
    translation (manual mode, translation off) never reads as "0 saved".
    ``instrumental`` tracks are a success outcome and are therefore named in the
    summary line; ``low_quality`` tracks are already part of ``translated`` and
    only extend the warning line, so a track is never counted twice.
    ``missing`` album tracks have no file and get their own line.
    ``untranslated`` tracks have their original lyrics saved (not requested,
    manual translation, or translation off) and get their own line, and one with
    what their translation is likely to take (``estimate`` for one track).
    ``extra_lines`` (HTML: the format of the files, the extensions' lines)
    close the summary.
    """
    details = _lyrics_details(synced, plain, instrumental, translated, total)
    lines = [
        t(
            "lyrics-saved",
            artist=artist_name,
            title=album_name,
            count=total,
            details=details,
        )
    ]
    if retranslate:
        lines.insert(0, t("retranslation-complete"))
    if low_quality > 0:
        lines.append(
            t(
                "lyrics-problems-partial",
                not_found=not_found,
                failed=failed,
                partial=low_quality,
            )
        )
    elif not_found > 0 or failed > 0:
        lines.append(t("lyrics-problems", not_found=not_found, failed=failed))
    if missing > 0:
        lines.append(t("lyrics-missing-tracks", count=missing))
    if untranslated > 0:
        lines.append(t("lyrics-untranslated", count=untranslated))
        if estimate:
            lines.append(f"💸 {msg_estimate(estimate, untranslated)}")
    return "\n".join([*lines, *extra_lines])


def msg_lyrics_track_retried(
    track_number: int,
    lyrics_status: str,
    artist_name: str,
    album_name: str,
    track_title: str,
) -> str:
    """Render the outcome of a single-track lyrics retry."""
    emoji = _lyrics_status_emoji(lyrics_status)
    return t(
        "lyrics-track-retried",
        number=str(track_number),
        status=Html(f"{emoji} {lyrics_status_label(lyrics_status)}"),
        artist=artist_name,
        album=album_name,
        title=track_title,
    )


def msg_request_failed(stage: str, error: str) -> str:
    """Render a failure line; a long error text is shortened."""
    return t("request-failed", stage=stage, error=shorten(error, ERROR_TEXT_LIMIT))


def render_lyrics_started(payload: Mapping[str, Any]) -> str:
    """Render the lyrics_started notification payload."""
    return msg_lyrics_started(
        artist_name=name_or_unknown(payload.get("artist_name")),
        album_name=card_subject(payload),
        total_tracks=to_int(payload.get("total_tracks")),
    )


def render_lyrics_completed(
    payload: Mapping[str, Any], extensions: BotRegistry | None = None
) -> str:
    """Render the ``lyrics_completed`` notification payload.

    A first run (not a re-translation) closes with the format of the files
    and the extensions' card lines.
    """
    retranslate = to_bool(payload.get("retranslate"))
    lines: list[str] = []
    if not retranslate:
        quality = msg_quality_line(
            payload.get("audio_quality"), to_bool(payload.get("lossy"))
        )
        if quality:
            lines.append(quality)
        if extensions is not None:
            for builder in extensions.card_lines:
                lines.extend(builder(payload))
    return msg_lyrics_completed(
        artist_name=name_or_unknown(payload.get("artist_name")),
        album_name=card_subject(payload),
        translated=to_int(payload.get("translated_tracks")),
        total=to_int(payload.get("total_tracks")),
        not_found=to_int(payload.get("not_found_tracks")),
        failed=to_int(payload.get("failed_tracks")),
        synced=to_int(payload.get("synced_tracks")),
        plain=to_int(payload.get("plain_tracks")),
        instrumental=to_int(payload.get("instrumental_tracks")),
        low_quality=to_int(payload.get("low_quality_tracks")),
        retranslate=retranslate,
        missing=to_int(payload.get("missing_tracks")),
        untranslated=to_int(payload.get("untranslated_tracks")),
        estimate=payload.get("estimate"),
        extra_lines=lines,
    )


def render_lyrics_track_retried(payload: Mapping[str, Any]) -> str:
    """Render the ``lyrics_track_retried`` notification payload."""
    return msg_lyrics_track_retried(
        track_number=to_int(payload.get("track_number")),
        lyrics_status=str(payload.get("lyrics_status") or ""),
        artist_name=name_or_unknown(payload.get("artist_name")),
        album_name=name_or_unknown(payload.get("album_name")),
        track_title=name_or_unknown(payload.get("track_title")),
    )


def render_request_failed(payload: Mapping[str, Any]) -> str:
    """Render the ``request_failed`` payload: the text of its problem code.

    A failure without a code names the stage and the backend's message.
    """
    if payload.get("error_code"):
        return f"❌ {failure_text(payload, ERROR_TEXT_LIMIT)}"
    return msg_request_failed(
        stage=str(payload.get("stage") or "unknown"),
        error=str(payload.get("error") or plain("unknown-error")),
    )


def render_library_scan_completed(payload: Mapping[str, Any]) -> str:
    """Render the ``library_scan_completed`` summary (sent without a card)."""
    registered = to_int(payload.get("registered"))
    settling = to_int(payload.get("settling"))
    if registered == 0:
        lines: list[str] = [t("scan-nothing-new")]
    else:
        lines = [t("scan-added", count=registered)]
        albums = payload.get("albums") or []
        for album in albums:
            artist = name_or_unknown(album.get("artist_name"))
            title = album.get("album_name") or plain("scan-single-track")
            lines.append(f"• {esc(shorten(f'{artist} — {title}', 120))}")
        if registered > len(albums):
            lines.append(t("and-more", count=registered - len(albums)))
        lines.append(t("scan-next"))
    if settling:
        lines.append(t("scan-settling", count=settling))
    return "\n".join(lines)


def render_library_scan_finished(payload: Mapping[str, Any]) -> str:
    """Render ``library_scan_finished``: every silent request of a scan is done."""
    failed = to_int(payload.get("failed"))
    lines = [t("scan-finished", count=to_int(payload.get("registered")))]
    if failed:
        lines.append(t("scan-failed", count=failed))
    return "\n".join(lines)


def render_inbox_import_completed(payload: Mapping[str, Any]) -> str:
    """Render ``inbox_import_completed``: what an import of own files did."""
    tracks, left = to_int(payload.get("tracks")), to_int(payload.get("left"))
    present = to_int(payload.get("present"))
    names = payload.get("names") or []
    lines: list[str] = [t("inbox-title") if tracks else t("inbox-nothing-new")]
    if tracks:
        lines.append(t("inbox-tracks", count=tracks))
        for album in names:
            title = f"{album.get('artist_name')} — {album.get('album_name')}"
            lines.append(f"• {esc(shorten(title, 120))}")
        more = to_int(payload.get("albums")) - len(names)
        if more > 0:
            lines.append(t("and-more", count=more))
    if present:
        lines.append(t("inbox-present", count=present))
    if left:
        lines.append(t("inbox-left", count=left))
    if payload.get("stopped"):
        reason = str(payload["stopped"]).replace("_", "-")
        lines.append(t(f"inbox-stopped-{reason}"))
    return "\n".join(lines)


def render_weekly_album(payload: Mapping[str, Any]) -> str:
    """Render ``weekly_album``: an album of the library worth another listen."""
    album = f"<b>{esc(payload['artist_name'])} — {esc(payload['album_name'])}</b>"
    if payload.get("year"):
        album += f" ({to_int(payload['year'])})"
    return "\n".join([f"📅 {t('weekly-title')}", album, t("weekly-hint")])


def render_disk_low(payload: Mapping[str, Any]) -> str:
    """Render ``disk_low``: the disk of the library is running full."""
    free = t(
        "storage-free",
        free=file_size(to_int(payload.get("free_bytes"))),
        total=file_size(to_int(payload.get("total_bytes"))),
    )
    return f"⚠️ <b>{t('disk-low-title')}</b>\n{free}"


def render_llm_budget(payload: Mapping[str, Any]) -> str:
    """Render ``llm_budget``: most of the day's budget is spent, or all of it."""
    percent = to_int(payload.get("percent"))
    return t(
        "budget-spent" if percent >= 100 else "budget-warning",
        percent=percent,
        spent=money(payload["spent_usd"]),
        budget=money(payload["budget_usd"]),
    )


def render_service_degraded(payload: Mapping[str, Any]) -> str:
    """Render ``service_degraded``: what stopped working, and why."""
    name = check_name(payload["check"], payload)
    why = problem_text(payload.get("code"), payload.get("params"))
    return f"{t('service-degraded', name=name)}\n{why}"


def render_service_recovered(payload: Mapping[str, Any]) -> str:
    """Render ``service_recovered``."""
    name = check_name(payload["check"], payload)
    minutes = number(to_int(payload.get("minutes")))
    lines = t("service-recovered", name=name), t("service-was-down", minutes=minutes)
    return "\n".join(lines)


def render_extension_job_finished(payload: Mapping[str, Any]) -> str:
    """Render ``extension_job_finished``: the container's text, or what failed."""
    done = payload.get("state") == "done"
    title = f"{'🧩' if done else '⚠️'} <b>{esc(payload.get('title') or '')}</b>"
    message = str(payload.get("message") or "")
    if message:
        return f"{title}\n{_escaped_within(message, REMOTE_TEXT_LIMIT)}"
    return title if done else f"{title}\n{problem_text(payload.get('error_code'))}"


def _escaped_within(text: str, limit: int) -> str:
    """``text`` as HTML, cut so that the markup of its signs fits as well."""
    kept = len(text)
    while len(esc(shorten(text, kept))) > limit:
        kept = kept * 9 // 10
    return esc(shorten(text, kept))


def _one_button(
    build: Callable[[Mapping[str, Any]], InlineKeyboardButton | None],
) -> Keyboard:
    """A keyboard of one button; none when it has nowhere to lead."""

    def keyboard(
        _request_id: str, payload: Mapping[str, Any]
    ) -> InlineKeyboardMarkup | None:
        button = build(payload)
        return InlineKeyboardMarkup(inline_keyboard=[[button]]) if button else None

    return keyboard


def _page_keyboard(mini_app_url: str, path: str, text: str) -> Keyboard:
    """A button that opens a page of the Mini App; ``text`` is a message id."""
    return _one_button(
        lambda _payload: build_page_button(mini_app_url, path, plain(text))
    )


def _retry_keyboard(
    request_id: str, payload: Mapping[str, Any]
) -> InlineKeyboardMarkup | None:
    """`[ 🔁 Retry ]` on a failure that can be repeated."""
    return build_retry_keyboard(request_id) if payload.get("can_retry") else None


def share_text(payload: Mapping[str, Any]) -> str:
    """What is sent next to a link to the release of a final summary."""
    return f"{name_or_unknown(payload.get('artist_name'))} — {card_subject(payload)}"


def _brief(text: str, payload: Mapping[str, Any]) -> str:
    """The first line of a message, and those after it up to a name in bold.

    A message that names nothing, because its card does, gets the name.
    """
    lines = text.split("\n")
    named = next((at for at, line in enumerate(lines) if "<b>" in line), None)
    if named is not None:
        return "\n".join(lines[: named + 1])
    if payload.get("artist_name"):
        artist = name_or_unknown(payload["artist_name"])
        return f"{lines[0]}\n<b>{esc(artist)} — {esc(card_subject(payload))}</b>"
    return lines[0]


def render_night_summary(
    payload: Mapping[str, Any], kinds: Mapping[str, NotificationKind]
) -> str:
    """What came in the quiet hours, each message by its beginning."""
    parts = [t("night-title")]
    for message in payload.get("messages") or []:
        kind = kinds.get(str(message.get("type")))
        if kind is not None:
            content = message.get("payload") or {}
            parts.append(_brief(kind.render(content), content))
    if more := to_int(payload.get("more")):
        parts.append(t("and-more", count=more))
    return "\n\n".join(parts)


def core_kinds(
    extensions: BotRegistry | None = None, mini_app_url: str = ""
) -> dict[str, NotificationKind]:
    """The core's notification types; their texts take the extensions' lines."""
    return {
        "lyrics_started": NotificationKind(render_lyrics_started, opens_card=True),
        "lyrics_completed": NotificationKind(
            lambda payload: render_lyrics_completed(payload, extensions),
            terminal=True,
            translatable=True,
            shareable=True,
        ),
        "lyrics_track_retried": NotificationKind(
            render_lyrics_track_retried, rerun=True
        ),
        "request_failed": NotificationKind(
            render_request_failed, keyboard=_retry_keyboard, terminal=True
        ),
        "library_scan_completed": NotificationKind(render_library_scan_completed),
        "library_scan_finished": NotificationKind(render_library_scan_finished),
        "inbox_import_completed": NotificationKind(
            render_inbox_import_completed, standalone=True
        ),
        "weekly_album": NotificationKind(
            render_weekly_album,
            keyboard=_one_button(
                lambda payload: build_library_button(
                    mini_app_url, "album", payload.get("album_id")
                )
            ),
            terminal=True,
            silent=True,
        ),
        "disk_low": NotificationKind(
            render_disk_low,
            keyboard=_page_keyboard(
                mini_app_url, "/settings?show=storage", "storage-title"
            ),
            standalone=True,
        ),
        "silence_found": NotificationKind(
            render_silence_found, keyboard=silence_keyboard, standalone=True
        ),
        "llm_budget": NotificationKind(render_llm_budget, standalone=True),
        "service_degraded": NotificationKind(
            render_service_degraded,
            keyboard=_page_keyboard(mini_app_url, "/doctor", "checks-title"),
            standalone=True,
        ),
        "service_recovered": NotificationKind(
            render_service_recovered, standalone=True
        ),
        "device_signed_in": NotificationKind(
            msg_signed_in, keyboard=signed_in_keyboard, standalone=True
        ),
        "device_codes_guessed": NotificationKind(msg_guessed, standalone=True),
        "extension_job_finished": NotificationKind(
            render_extension_job_finished,
            keyboard=_one_button(
                lambda payload: build_page_button(
                    mini_app_url,
                    str(payload.get("open_path") or ""),
                    plain("remote-open-button"),
                )
            ),
            terminal=True,
        ),
    }


def notification_kinds(
    extensions: BotRegistry | None = None, mini_app_url: str = ""
) -> dict[str, NotificationKind]:
    """Every notification type the bot delivers: the core's and the extensions'.

    An extension may not take over a core type.
    """
    kinds = core_kinds(extensions, mini_app_url)
    added = {} if extensions is None else extensions.notification_handlers
    for name, kind in added.items():
        if name in kinds or name == NIGHT_SUMMARY:
            raise ExtensionError(f"notification type {name!r} belongs to the core")
        kinds[name] = kind
    kinds[NIGHT_SUMMARY] = NotificationKind(
        lambda payload: render_night_summary(payload, kinds), standalone=True
    )
    return kinds
