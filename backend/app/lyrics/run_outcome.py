"""What a lyrics run has come to: the request's status and its counts."""

from __future__ import annotations

from collections import Counter

from app.db.lyrics_statuses import (
    LYRICS_FAILED,
    LYRICS_INSTRUMENTAL,
    LYRICS_NOT_FOUND,
    LYRICS_PENDING,
    LYRICS_PLAIN,
    LYRICS_SUCCESS_STATUSES,
    LYRICS_SYNCED,
    LYRICS_TRANSLATED,
    LYRICS_TRANSLATED_LOW_QUALITY,
    LYRICS_UNTRANSLATED,
)
from app.db.models import Request
from app.db.statuses import STATUS_COMPLETED, STATUS_COMPLETED_PARTIAL
from app.lyrics.run_hooks import TrackLister


def outcome_of(
    request: Request | None, lister: TrackLister | None
) -> tuple[str, dict[str, int]]:
    """The terminal status of a request and the counts of its summary.

    ``completed`` needs at least one track, all of them in
    :data:`~app.db.lyrics_statuses.LYRICS_SUCCESS_STATUSES`, and an album
    the track lister does not call partial
    (:meth:`~app.lyrics.run_hooks.TrackLister.missing_tracks`); anything else
    is ``completed_partial``. The counts always satisfy ``translated +
    not_found + failed + instrumental + untranslated == total``
    (``translated_tracks`` includes the low-quality ones).
    """
    tracks = request.tracks if request is not None else []
    missing = lister.missing_tracks(request) if request and lister else 0
    statuses = Counter(track.lyrics_status or LYRICS_PENDING for track in tracks)
    kinds = Counter(track.lyrics_kind for track in tracks)
    good = bool(tracks) and statuses.keys() <= LYRICS_SUCCESS_STATUSES and not missing
    low_quality = statuses[LYRICS_TRANSLATED_LOW_QUALITY]
    return STATUS_COMPLETED if good else STATUS_COMPLETED_PARTIAL, {
        "total_tracks": len(tracks),
        "translated_tracks": statuses[LYRICS_TRANSLATED] + low_quality,
        "low_quality_tracks": low_quality,
        "not_found_tracks": statuses[LYRICS_NOT_FOUND],
        "failed_tracks": statuses[LYRICS_FAILED],
        "instrumental_tracks": statuses[LYRICS_INSTRUMENTAL],
        "untranslated_tracks": statuses[LYRICS_UNTRANSLATED],
        "synced_tracks": kinds[LYRICS_SYNCED],
        "plain_tracks": kinds[LYRICS_PLAIN],
        "missing_tracks": missing,
    }
