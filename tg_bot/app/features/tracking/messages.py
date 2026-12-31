"""Tracking feature message templates: status, history, empty states."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.core.formatting import short_date
from app.core.messages import (
    esc,
    failure_text,
    fit_message,
    lyrics_status_label,
    msg_quality_line,
    name_or_unknown,
)
from app.core.texts import t
from app.extensions import BotRegistry

#: Longest request error (characters, before escaping) shown in the detail.
_ERROR_TEXT_LIMIT = 500

# request statuses of the core, texts ``status-<status>``; extensions add theirs
_STATUSES = (
    "queued",
    "importing",
    "imported",
    "processing_lyrics",
    "completed",
    "completed_partial",
    "failed",
    "cancelled",
)

_UNKNOWN_STATUS_EMOJI = "❔"
# instead of the status: the files of the request were deleted
_DELETED_EMOJI = "🗑"

_TRACK_STATUS_EMOJI: dict[str, str] = {
    "pending": "⏳",
    "not_found": "🚫",
    "translated": "✅",
    "translated_low_quality": "⚠️",
    "failed": "⚠️",
    "instrumental": "🎹",
    "untranslated": "🌐",
}


def status_texts(extensions: BotRegistry | None = None) -> Mapping[str, str]:
    """Message id of every request status: the core's and the extensions'."""
    texts = {status: f"status-{status}" for status in _STATUSES}
    return texts if extensions is None else {**texts, **extensions.status_texts}


def msg_status(status: str, extensions: BotRegistry | None = None) -> str:
    message_id = status_texts(extensions).get(status)
    if message_id is None:
        return t("request-status", status=status)
    return f"{t(f'{message_id}-emoji')} {t(message_id)}"


def _status_emoji(status: str, extensions: BotRegistry | None) -> str:
    """The emoji of a status, before a request's title."""
    message_id = status_texts(extensions).get(status)
    return t(f"{message_id}-emoji") if message_id else _UNKNOWN_STATUS_EMOJI


def _day(value: str) -> str:
    """The day of an ISO timestamp in the reader's language."""
    try:
        return short_date(datetime.fromisoformat(value))
    except ValueError:
        return value


def _title(artist_name: Any, subject: Any) -> str:
    """ "Artist — Album" with the parts that are known."""
    parts = [str(part) for part in (artist_name, subject) if part]
    return " — ".join(parts) or name_or_unknown(None)


def msg_history_item(
    status: str,
    artist_name: str | None,
    album_name: str | None,
    created_at: str | None,
    extensions: BotRegistry | None = None,
    deleted: bool = False,
) -> str:
    title = _title(artist_name, album_name)
    date_part = f" ({_day(created_at)})" if created_at else ""
    emoji = _DELETED_EMOJI if deleted else _status_emoji(status, extensions)
    return f"{emoji} {esc(title)}{esc(date_part)}"


def msg_history(
    items: Sequence[Mapping[str, Any]],
    query: str = "",
    page: int = 1,
    pages: int = 1,
    extensions: BotRegistry | None = None,
) -> str:
    """A page of `/history`: what is searched, the requests, the page number.

    The words stand in the only ``<code>`` of the message: a tap on the pager
    reads them back from there.
    """
    if not items and not query:
        return msg_no_requests()
    lines: list[str] = [t("history-search", query=query), ""] if query else []
    if not items:
        lines.append(t("history-nothing-found"))
    for item in items:
        track = item.get("track_title") if item.get("request_type") == "track" else None
        lines.append(
            msg_history_item(
                status=str(item.get("status") or ""),
                artist_name=item.get("artist_name"),
                album_name=track or item.get("album_name"),
                created_at=item.get("created_at"),
                extensions=extensions,
                deleted=bool(item.get("deleted_at")),
            )
        )
    if pages > 1 and items:
        lines += ["", t("history-page", page=page, pages=pages)]
    return fit_message("\n".join(lines))


def msg_queue(queue: Mapping[str, Any], extensions: BotRegistry | None = None) -> str:
    """What is under way for everybody: title, state, progress and person."""
    items = queue.get("items") or []
    if not items:
        return t("queue-empty")
    blocks = [t("queue-title")]
    blocks += [_queue_item(item, extensions) for item in items]
    more = int(queue.get("total") or 0) - len(items)
    if more > 0:
        blocks.append(t("queue-more", count=more))
    return fit_message("\n\n".join(blocks))


def _queue_item(item: Mapping[str, Any], extensions: BotRegistry | None) -> str:
    track = item.get("track_title") if item.get("request_type") == "track" else None
    title = _title(item.get("artist_name"), track or item.get("album_name"))
    facts = [msg_status(str(item.get("status") or ""), extensions)]
    if item.get("percent") is not None:
        facts.append(t("queue-percent", percent=int(item["percent"])))
    if item.get("own"):
        facts.append(t("queue-own"))
    elif item.get("person"):
        facts.append(f"👤 {esc(item['person'])}")
    return f"<b>{esc(title)}</b>\n{' · '.join(facts)}"


def msg_request_detail(
    request: Mapping[str, Any], extensions: BotRegistry | None = None
) -> str:
    """Render a full request status with a per-track lyrics summary.

    For track requests the status line shows the track title instead of the
    album name; the format of the files, the error and the extensions' card
    lines follow. A track without translatable content is reported as
    ``🎹 instrumental`` rather than as a missing-lyrics failure, and a partial
    translation as ``⚠️ translated (partial)``.
    """
    status = request.get("status") or "queued"
    artist_name = request.get("artist_name")
    album_name = request.get("album_name")
    if request.get("request_type") == "track" and request.get("track_title"):
        album_name = request["track_title"]
    title = _title(artist_name, album_name)
    lines = [
        f"{_status_emoji(status, extensions)} <b>{esc(title)}</b>",
        msg_status(status, extensions),
    ]
    if request.get("deleted_at"):
        lines.append(f"{_DELETED_EMOJI} {t('deletion-mark')}")
    quality = msg_quality_line(request.get("audio_quality"), bool(request.get("lossy")))
    if quality:
        lines.append(quality)
    if request.get("error") or request.get("error_code"):
        lines.append(f"⚠️ {failure_text(request, _ERROR_TEXT_LIMIT)}")
    if extensions is not None:
        for builder in extensions.card_lines:
            lines.extend(builder(request))
    tracks = request.get("tracks") or []
    if tracks:
        lines.append("")
        for track in tracks:
            track_status = track.get("lyrics_status") or "pending"
            icon = _TRACK_STATUS_EMOJI.get(track_status, "⬜")
            title = esc(name_or_unknown(track.get("title")))
            lines.append(f"{icon} {title} — {lyrics_status_label(track_status)}")
    return fit_message("\n".join(lines))


def msg_status_usage() -> str:
    return t("request-status-usage")


def msg_no_requests() -> str:
    return t("no-requests")
