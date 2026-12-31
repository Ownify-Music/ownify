"""Lyrics feature message templates: preview and single retry."""

from typing import Any

from app.core.messages import esc, lyrics_status_label, name_or_unknown
from app.core.texts import Html, plain, t


def _usage(command: str) -> str:
    """How to call a command that takes a request and one of its tracks."""
    return t(
        "command-usage",
        usage=Html(f"<code>{command} {{request_id}} {{track_number}}</code>"),
        example=Html(f"<code>{command} 9b2f6c1e... 3</code>"),
    )


def msg_retrylyrics_usage() -> str:
    return _usage("/retrylyrics")


def msg_lyrics_usage() -> str:
    return _usage("/lyrics")


def msg_retrylyrics_started(request_id: str, track_number: int) -> str:
    return t("lyrics-retry-started", number=str(track_number), id=request_id)


def msg_lyrics_edited() -> str:
    return f"✏️ {t('lyrics-replace-question')}"


def msg_lyrics_preview(
    title: Any,
    track_number: int,
    lyrics_status: Any,
    source_language: str | None,
    content: str,
    content_truncated: bool,
) -> str:
    """Render a lyrics preview: header line, status/language line, content."""
    language = (source_language or "").strip() or plain("lyrics-unknown")
    lines = [
        t(
            "lyrics-preview",
            title=name_or_unknown(title),
            number=str(track_number),
            status=lyrics_status_label(lyrics_status),
            language=language,
        ),
        f"<pre>{esc(content)}</pre>",
    ]
    if content_truncated:
        lines.append(t("lyrics-truncated"))
    return "\n".join(lines)
