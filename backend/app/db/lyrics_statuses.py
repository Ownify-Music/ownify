"""Values of ``tracks.lyrics_status`` and ``tracks.lyrics_kind``."""

from __future__ import annotations

LYRICS_PENDING = "pending"
LYRICS_NOT_FOUND = "not_found"
LYRICS_TRANSLATED = "translated"
LYRICS_TRANSLATED_LOW_QUALITY = "translated_low_quality"
LYRICS_INSTRUMENTAL = "instrumental"
# Written in the original only: translation is off for the server or was not
# wanted for this track, or the model's budget was spent. A later run may
# translate it.
LYRICS_UNTRANSLATED = "untranslated"
LYRICS_FAILED = "failed"

TRANSLATED_STATUSES = frozenset({LYRICS_TRANSLATED, LYRICS_TRANSLATED_LOW_QUALITY})
# Outcomes that count as success for the request: when all its tracks have
# one of them, it ends as ``completed``.
LYRICS_SUCCESS_STATUSES = TRANSLATED_STATUSES | {
    LYRICS_UNTRANSLATED,
    LYRICS_INSTRUMENTAL,
}

LYRICS_SYNCED = "synced"
LYRICS_PLAIN = "plain"
