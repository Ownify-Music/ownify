"""Track records of an album lyrics run.

A lyrics run works on lightweight records snapshotted from the request's
track rows; extensions may complete them (:mod:`app.lyrics.run_hooks`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.db.models import Track


def records_from_tracks(tracks: Sequence[Track]) -> list[dict[str, Any]]:
    """Snapshot track rows into lightweight processing records."""
    return [
        {
            "id": track.id,
            "title": track.title,
            "artist_name": track.artist_name,
            "album_name": track.album_name,
            "file_path": track.file_path,
            "duration": track.duration,
            "disc_number": track.disc_number,
            "track_number": track.track_number,
            "wanted": track.wanted,
        }
        for track in tracks
    ]
