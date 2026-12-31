"""The sound of the tracks: loudness, silence, and what is still to measure."""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Track, _utc_now


async def update_track_audio(
    session: AsyncSession,
    track_id: int,
    *,
    rg_track_gain: float | None,
    rg_album_gain: float | None,
    rg_track_peak: float | None,
    rg_album_peak: float | None,
    loudness_lufs: float | None,
    loudness_range_lu: float | None = None,
    enc_delay: int | None,
    enc_padding: int | None,
    leading_silence_ms: int | None,
    trailing_silence_ms: int | None,
    audio_analyzed_at: str,
) -> Track | None:
    """Persist one track's audio-analysis results in a single UPDATE.

    ``audio_analyzed_at`` is the ISO-UTC completion timestamp — the
    idempotency marker the audio pipeline and the backfill rely on.
    """
    track = await session.get(Track, track_id)
    if track is None:
        return None
    track.rg_track_gain = rg_track_gain
    track.rg_album_gain = rg_album_gain
    track.rg_track_peak = rg_track_peak
    track.rg_album_peak = rg_album_peak
    track.loudness_lufs = loudness_lufs
    track.loudness_range_lu = loudness_range_lu
    track.enc_delay = enc_delay
    track.enc_padding = enc_padding
    track.leading_silence_ms = leading_silence_ms
    track.trailing_silence_ms = trailing_silence_ms
    if leading_silence_ms is not None and track.silence_state is None:
        track.silence_state = "measured"
    track.audio_analyzed_at = audio_analyzed_at
    track.updated_at = _utc_now()
    await session.commit()
    return track


async def set_track_loudness_range(
    session: AsyncSession, track_id: int, loudness_range_lu: float
) -> None:
    """Store the range of a track that was analyzed before it was kept."""
    await session.execute(
        update(Track)
        .where(Track.id == track_id)
        .values(loudness_range_lu=loudness_range_lu)
    )
    await session.commit()


async def update_track_album_gain(
    session: AsyncSession,
    track_id: int,
    *,
    rg_album_gain: float,
    rg_album_peak: float,
) -> Track | None:
    """Refresh only the album ReplayGain columns of an analyzed track.

    Used when a re-run re-measures the album after new tracks were analyzed;
    the per-track columns and ``audio_analyzed_at`` stay as they are.
    """
    track = await session.get(Track, track_id)
    if track is None:
        return None
    track.rg_album_gain = rg_album_gain
    track.rg_album_peak = rg_album_peak
    track.updated_at = _utc_now()
    await session.commit()
    return track


async def list_request_ids_missing_audio(
    session: AsyncSession,
    force: bool = False,
) -> list[str]:
    """Return the ids of requests owning tracks that need audio analysis.

    A track qualifies when its ``file_path`` is set AND either
    ``audio_analyzed_at`` is NULL (never analyzed) or ``force`` is true
    (re-analysis). Only the distinct request ids are fetched — the backfill
    never loads the track rows of the whole library. Ordered by request id.
    """
    stmt = (
        select(Track.request_id)
        .where(Track.file_path.is_not(None))
        .distinct()
        .order_by(Track.request_id.asc())
    )
    if not force:
        stmt = stmt.where(Track.audio_analyzed_at.is_(None))
    return [str(request_id) for request_id in (await session.execute(stmt)).scalars()]


async def reset_tracks_audio_analysis(
    session: AsyncSession,
    request_id: str,
) -> int:
    """Clear the audio-analysis marker on a request's file-backed tracks.

    Force semantics for the per-request re-analysis endpoint: every track
    with a ``file_path`` loses its ``audio_analyzed_at`` marker so the
    pipeline re-analyzes and re-tags it. Returns the number of tracks reset.
    """
    stmt = select(Track).where(
        Track.request_id == request_id,
        Track.file_path.is_not(None),
    )
    tracks = list((await session.execute(stmt)).scalars().all())
    for track in tracks:
        track.audio_analyzed_at = None
        track.updated_at = _utc_now()
    if tracks:
        await session.commit()
    return len(tracks)
