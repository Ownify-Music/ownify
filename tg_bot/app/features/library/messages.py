"""Library feature message templates."""

import html
from typing import Any

from app.core.formatting import file_size
from app.core.texts import Html, t

_SEPARATOR = " · "


def msg_scan_started() -> str:
    return t("scan-started")


def msg_stats(stats: dict[str, Any]) -> str:
    """The library in numbers; a line without its data is left out."""
    lines = [f"<b>{t('stats-title')}</b>"]
    if stats["albums"] is None:
        lines.append(t("stats-catalog-down"))
    else:
        lines.append(
            _SEPARATOR.join(
                (
                    t("album-count", count=stats["albums"]),
                    t("track-count", count=stats["tracks"]),
                    t("artist-count", count=stats["artists"]),
                )
            )
        )
    if stats["size_bytes"] is not None:
        lines.append(f"💾 {t('stats-size', size=file_size(stats['size_bytes']))}")
    lyrics = stats["lyrics"]
    if lyrics is not None:
        lines.append(
            f"📝 {t('stats-lyrics', translated=lyrics['translated'], synced=lyrics['synced'])}"
        )
    if stats["genres"]:
        names = [html.escape(genre["name"], quote=False) for genre in stats["genres"]]
        lines.append(f"🎼 {_SEPARATOR.join(names)}")
    return Html("\n".join(lines))
