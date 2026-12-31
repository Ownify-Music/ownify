"""The public places the lyrics search looks in, in the order it asks them."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LyricsSite:
    """``name`` as ``syncedlyrics`` and ``LYRICS_PROVIDERS`` write it."""

    name: str
    label: str
    address: str


LYRICS_SITES: tuple[LyricsSite, ...] = (
    LyricsSite("musixmatch", "Musixmatch", "https://apic-desktop.musixmatch.com"),
    LyricsSite("lrclib", "LRCLIB", "https://lrclib.net"),
    LyricsSite("netease", "NetEase", "https://music.163.com"),
    LyricsSite("megalobiz", "Megalobiz", "https://www.megalobiz.com"),
    LyricsSite("genius", "Genius", "https://genius.com"),
)


def sites_of(chosen: tuple[str, ...]) -> list[LyricsSite]:
    """The chosen places; nothing chosen = all of them."""
    return [site for site in LYRICS_SITES if not chosen or site.name in chosen]
