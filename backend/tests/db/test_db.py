"""Unit tests for the database layer using an in-memory SQLite session."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.request_rows import requests_of

import app.db.models  # noqa: F401
from app.db.base import Base, apply_sqlite_pragmas, engine, store_json
from app.db.models import Track
from app.db.repository import (
    create_request,
    find_requests_with_resolved_metadata,
    get_request,
    get_request_with_tracks,
    is_event_processed,
    list_request_ids_missing_audio,
    mark_event_processed,
    update_request_gapless,
    update_request_resolution,
    update_request_status,
    update_request_telegram_message,
    update_track_album_gain,
    update_track_audio,
    update_track_lyrics_result,
    upsert_tracks_from_webhook,
)


@pytest.fixture
async def db_session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_fresh_schema_contains_phase3_columns(db_session: AsyncSession):
    """Fresh ORM schema includes card coordinates and playlist parent link."""
    columns = await db_session.run_sync(
        lambda sync_session: {
            column["name"]
            for column in inspect(sync_session.bind).get_columns("requests")
        }
    )
    assert {
        "telegram_chat_id",
        "telegram_message_id",
        "parent_request_id",
    }.issubset(columns)


@pytest.mark.asyncio
async def test_request_round_trip(db_session: AsyncSession):
    """Create a request and fetch it back to verify the columns survive."""
    created = await create_request(
        db_session,
        telegram_user_id=42,
        source_type="link",
        source_url="https://music.example/album/1DFixLWuPkv3KT3TnV35m3",
    )
    assert created.id is not None and len(created.id) == 32
    assert created.status == "queued"
    assert created.source_type == "link"

    fetched = await get_request(db_session, created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.telegram_user_id == 42

    updated = await update_request_status(db_session, created.id, "searching")
    assert updated is not None and updated.status == "searching"
    assert updated.updated_at >= created.updated_at


@pytest.mark.asyncio
async def test_create_and_update_telegram_coordinates(db_session: AsyncSession):
    """Card coordinates persist on insert and can be updated later."""
    created = await create_request(
        db_session,
        telegram_user_id=42,
        source_type="link",
        telegram_chat_id=100,
        telegram_message_id=200,
    )
    assert created.telegram_chat_id == 100
    assert created.telegram_message_id == 200

    updated = await update_request_telegram_message(db_session, created.id, 300, 400)
    assert updated is not None
    assert updated.telegram_chat_id == 300
    assert updated.telegram_message_id == 400
    assert await update_request_telegram_message(db_session, "missing", 1, 2) is None


@pytest.mark.asyncio
async def test_request_not_found(db_session: AsyncSession):
    """A missing request returns None, not an exception."""
    assert await get_request(db_session, "deadbeef") is None
    assert await update_request_status(db_session, "nope", "failed") is None


_TERMINAL = frozenset({"completed", "completed_partial", "failed", "cancelled"})


@pytest.mark.asyncio
async def test_update_status_never_from_keeps_terminal_state(db_session: AsyncSession):
    """A transition never fires from a listed state; nothing is written."""
    created = await create_request(db_session, 42, "link")
    await update_request_status(db_session, created.id, "cancelled", error="x")

    refused = await update_request_status(
        db_session, created.id, "imported", never_from=_TERMINAL
    )

    assert refused is None
    row = await get_request(db_session, created.id)
    assert row is not None and row.status == "cancelled" and row.error == "x"


@pytest.mark.asyncio
async def test_update_status_never_from_allows_other_states(db_session: AsyncSession):
    """``never_from`` lets a non-listed state through and stores the error."""
    created = await create_request(db_session, 42, "link")

    updated = await update_request_status(
        db_session, created.id, "failed", error="boom", never_from=_TERMINAL
    )

    assert updated is not None
    assert updated.status == "failed" and updated.error == "boom"


@pytest.mark.asyncio
async def test_update_status_only_from(db_session: AsyncSession):
    """``only_from`` refuses any state outside the allow-list."""
    created = await create_request(db_session, 42, "link")

    assert (
        await update_request_status(
            db_session, created.id, "processing_lyrics", only_from=_TERMINAL
        )
        is None
    )
    await update_request_status(db_session, created.id, "completed")
    claimed = await update_request_status(
        db_session, created.id, "processing_lyrics", only_from=_TERMINAL
    )
    assert claimed is not None and claimed.status == "processing_lyrics"


@pytest.mark.asyncio
async def test_update_status_without_commit_rolls_back(db_session: AsyncSession):
    """``commit=False`` leaves the write to the caller's transaction."""
    created = await create_request(db_session, 42, "link")
    request_id = created.id

    pending = await update_request_status(
        db_session, request_id, "searching", commit=False
    )
    assert pending is not None and pending.status == "searching"
    await db_session.rollback()

    stored = await db_session.execute(
        text("SELECT status FROM requests WHERE id = :id"), {"id": request_id}
    )
    assert stored.scalar_one() == "queued"


@pytest.mark.asyncio
async def test_concurrent_claims_exactly_one_wins(tmp_path: Path):
    """Two sessions claiming the same request: the second sees the first's write."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'claim.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        created = await create_request(session, 42, "link")
        await update_request_status(session, created.id, "completed")
    request_id = created.id

    async def _claim() -> bool:
        async with factory() as session:
            claimed = await update_request_status(
                session,
                request_id,
                "processing_lyrics",
                only_from=_TERMINAL,
                commit=False,
            )
            await asyncio.sleep(0.05)
            await session.commit()
            return claimed is not None

    try:
        results = await asyncio.gather(_claim(), _claim())
    finally:
        await engine.dispose()

    assert sorted(results) == [False, True]


@pytest.mark.asyncio
async def test_event_dedupe(db_session: AsyncSession):
    """mark_event_processed then is_event_processed must agree."""
    event_id = "a" * 64
    assert await is_event_processed(db_session, event_id) is False
    await mark_event_processed(db_session, event_id, "On Grab")
    assert await is_event_processed(db_session, event_id) is True


@pytest.mark.asyncio
async def test_tracks_and_pending_lyrics(db_session: AsyncSession):
    """Upsert tracks, update lyrics result, and query pending rows."""
    request = await create_request(
        db_session,
        telegram_user_id=7,
        source_type="text",
        source_url=None,
    )
    tracks = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Airbag",
                "track_number": 1,
                "file_path": "/music/Radiohead/OK Computer/01 - Airbag.flac",
            },
            {
                "title": "Paranoid Android",
                "track_number": 2,
                "file_path": "/music/Radiohead/OK Computer/02 - Paranoid Android.flac",
                "duration": 384,
            },
        ],
    )
    assert len(tracks) == 2
    assert tracks[1].duration == 384

    assert (
        await update_track_lyrics_result(
            db_session,
            tracks[1].id,
            "translated",
            kind="synced",
            file_path="/music/Radiohead/OK Computer/02 - Paranoid Android.lrc",
        )
        is not None
    )

    upserted_again = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [{"title": "Airbag", "track_number": 1}],
    )
    assert len(upserted_again) == 1
    assert upserted_again[0].id == tracks[0].id

    history = await requests_of(db_session, 7)
    assert len(history) == 1
    assert history[0].id == request.id


_DISC_ONE = "/music/Artist/Deluxe/1-01 - Intro.flac"
_DISC_TWO = "/music/Artist/Deluxe/2-01 - Intro (Live).flac"


@pytest.mark.asyncio
async def test_upsert_keeps_same_track_number_on_different_discs(
    db_session: AsyncSession,
):
    """Imports of a 2-CD album keep one row per file."""
    request = await create_request(db_session, telegram_user_id=7, source_type="text")
    tracks = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Intro",
                "track_number": 1,
                "disc_number": 1,
                "file_path": _DISC_ONE,
            },
            {
                "title": "Intro (Live)",
                "track_number": 1,
                "disc_number": 2,
                "file_path": _DISC_TWO,
            },
        ],
    )

    assert len({track.id for track in tracks}) == 2
    loaded = await get_request_with_tracks(db_session, request.id)
    assert loaded is not None
    rows = sorted(
        (t.disc_number, t.track_number, t.title, t.file_path) for t in loaded.tracks
    )
    assert rows == [
        (1, 1, "Intro", _DISC_ONE),
        (2, 1, "Intro (Live)", _DISC_TWO),
    ]


@pytest.mark.asyncio
async def test_upsert_matches_by_file_path(
    db_session: AsyncSession,
):
    """A re-import of the same file updates its row instead of adding one."""
    request = await create_request(db_session, telegram_user_id=7, source_type="text")
    (first,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [{"title": "Intro", "track_number": 1, "file_path": _DISC_ONE}],
    )
    (again,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Intro",
                "track_number": 1,
                "disc_number": 1,
                "file_path": _DISC_ONE,
                "duration": 61,
            }
        ],
    )

    assert again.id == first.id
    assert again.disc_number == 1
    assert again.duration == 61


@pytest.mark.asyncio
async def test_upsert_without_path_narrows_by_disc_number(db_session: AsyncSession):
    """Entries without a path match the number on the SAME disc only."""
    request = await create_request(db_session, telegram_user_id=7, source_type="text")
    await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Intro",
                "track_number": 1,
                "disc_number": 1,
                "file_path": _DISC_ONE,
            },
            {
                "title": "Intro (Live)",
                "track_number": 1,
                "disc_number": 2,
                "file_path": _DISC_TWO,
            },
        ],
    )

    (updated,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [{"title": "Intro (Live, Remastered)", "track_number": 1, "disc_number": 2}],
    )

    loaded = await get_request_with_tracks(db_session, request.id)
    assert loaded is not None
    by_disc = {t.disc_number: t for t in loaded.tracks}
    assert len(loaded.tracks) == 2
    assert updated.id == by_disc[2].id
    assert by_disc[2].title == "Intro (Live, Remastered)"
    assert by_disc[1].title == "Intro"


@pytest.mark.asyncio
async def test_update_track_lyrics_result_sets_all_fields(db_session: AsyncSession):
    """update_track_lyrics_result writes status, kind, and file path together."""
    request = await create_request(db_session, telegram_user_id=9, source_type="text")
    (track,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Airbag",
                "track_number": 1,
                "file_path": "/music/Radiohead/OK Computer/01 - Airbag.flac",
            }
        ],
    )

    translated = await update_track_lyrics_result(
        db_session,
        track.id,
        "translated",
        kind="plain",
        file_path="/music/Radiohead/OK Computer/01 - Airbag.txt",
    )
    assert translated is not None
    assert translated.lyrics_status == "translated"
    assert translated.lyrics_kind == "plain"
    assert translated.lyrics_file_path == "/music/Radiohead/OK Computer/01 - Airbag.txt"

    cleared = await update_track_lyrics_result(db_session, track.id, "not_found")
    assert cleared is not None
    assert cleared.lyrics_status == "not_found"
    assert cleared.lyrics_kind is None
    assert cleared.lyrics_file_path is None

    assert await update_track_lyrics_result(db_session, 999999, "failed") is None


@pytest.mark.asyncio
async def test_update_request_resolution(db_session: AsyncSession):
    """Verify updating artist and album resolution metadata on a request."""
    assert (
        await update_request_resolution(
            db_session, "deadbeef", "Radiohead", "OK Computer"
        )
        is None
    )

    created = await create_request(
        db_session,
        telegram_user_id=42,
        source_type="link",
        source_url="https://music.example/album/1DFixLWuPkv3KT3TnV35m3",
    )
    assert created.artist_name is None
    assert created.album_name is None

    updated = await update_request_resolution(
        db_session,
        created.id,
        artist_name="Radiohead",
        album_name="OK Computer",
    )
    assert updated is not None
    assert updated.artist_name == "Radiohead"
    assert updated.album_name == "OK Computer"
    assert updated.updated_at >= created.updated_at

    fetched = await get_request(db_session, created.id)
    assert fetched is not None
    assert fetched.artist_name == "Radiohead"
    assert fetched.album_name == "OK Computer"


@pytest.mark.asyncio
async def test_get_request_with_tracks(db_session: AsyncSession):
    """Verify eager loading of tracks relationship on a request."""
    assert await get_request_with_tracks(db_session, "deadbeef") is None

    req = await create_request(
        db_session,
        telegram_user_id=100,
        source_type="text",
        source_url=None,
    )
    request_id = req.id

    fetched_empty = await get_request_with_tracks(db_session, request_id)
    assert fetched_empty is not None
    assert fetched_empty.id == request_id
    assert fetched_empty.tracks == []

    await upsert_tracks_from_webhook(
        db_session,
        request_id,
        [
            {
                "title": "Subterranean Homesick Alien",
                "track_number": 3,
                "file_path": "/music/Radiohead/OK Computer/03 - Subterranean Homesick Alien.flac",
            },
            {
                "title": "Exit Music (For a Film)",
                "track_number": 4,
                "file_path": "/music/Radiohead/OK Computer/04 - Exit Music.flac",
            },
        ],
    )

    db_session.expire_all()

    fetched_with_tracks = await get_request_with_tracks(db_session, request_id)
    assert fetched_with_tracks is not None
    assert len(fetched_with_tracks.tracks) == 2
    track_titles = {t.title for t in fetched_with_tracks.tracks}
    assert track_titles == {
        "Subterranean Homesick Alien",
        "Exit Music (For a Film)",
    }


@pytest.mark.asyncio
async def test_find_requests_with_resolved_metadata(db_session: AsyncSession):
    """Verify querying requests with resolved metadata, status filtering, and sorting."""

    await create_request(db_session, telegram_user_id=1, source_type="text")

    r_partial = await create_request(db_session, telegram_user_id=2, source_type="text")
    r_partial.artist_name = "Radiohead"
    await db_session.commit()

    r1 = await create_request(db_session, telegram_user_id=3, source_type="text")
    await update_request_resolution(db_session, r1.id, "Radiohead", "OK Computer")
    await update_request_status(db_session, r1.id, "searching")

    r2 = await create_request(db_session, telegram_user_id=4, source_type="text")
    await update_request_resolution(db_session, r2.id, "Pink Floyd", "The Wall")
    await update_request_status(db_session, r2.id, "importing")

    res_all = await find_requests_with_resolved_metadata(db_session)
    assert len(res_all) == 2
    assert [r.id for r in res_all] == [r2.id, r1.id]

    res_filtered = await find_requests_with_resolved_metadata(
        db_session, statuses=["searching"]
    )
    assert len(res_filtered) == 1
    assert res_filtered[0].id == r1.id

    assert (
        await find_requests_with_resolved_metadata(db_session, statuses=["completed"])
        == []
    )


@pytest.mark.sqlite
@pytest.mark.asyncio
async def test_wal_pragmas_on_pooled_connections(tmp_path):
    """The pragma listener applies WAL settings to every pooled connection."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    apply_sqlite_pragmas(engine.sync_engine)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        journal = (await session.execute(text("PRAGMA journal_mode"))).scalar()
        busy_timeout = (await session.execute(text("PRAGMA busy_timeout"))).scalar()
        foreign_keys = (await session.execute(text("PRAGMA foreign_keys"))).scalar()
        synchronous = (await session.execute(text("PRAGMA synchronous"))).scalar()

    assert journal == "wal"
    assert busy_timeout == 5000
    assert foreign_keys == 1
    assert synchronous == 1  # NORMAL

    # A second connection from the pool must observe the same pragmas —
    # proving the listener fires per connection, not once per process.
    async with session_factory() as session:
        journal2 = (await session.execute(text("PRAGMA journal_mode"))).scalar()
        busy_timeout2 = (await session.execute(text("PRAGMA busy_timeout"))).scalar()
        foreign_keys2 = (await session.execute(text("PRAGMA foreign_keys"))).scalar()
        synchronous2 = (await session.execute(text("PRAGMA synchronous"))).scalar()

    assert journal2 == "wal"
    assert busy_timeout2 == 5000
    assert foreign_keys2 == 1
    assert synchronous2 == 1

    await engine.dispose()


# ─── Audio columns ────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_update_track_audio_round_trip(db_session: AsyncSession):
    """update_track_audio persists every audio column by primary key."""
    request = await create_request(db_session, telegram_user_id=5, source_type="text")
    (track,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Airbag",
                "track_number": 1,
                "file_path": "/music/Radiohead/OK Computer/01 - Airbag.flac",
            }
        ],
    )

    updated = await update_track_audio(
        db_session,
        track.id,
        rg_track_gain=-3.8,
        rg_album_gain=-2.9,
        rg_track_peak=0.988831,
        rg_album_peak=1.000001,
        loudness_lufs=-14.2,
        enc_delay=None,
        enc_padding=None,
        leading_silence_ms=120,
        trailing_silence_ms=340,
        audio_analyzed_at="2025-01-02T03:04:05+00:00",
    )
    assert updated is not None
    assert updated.rg_track_gain == -3.8
    assert updated.rg_album_gain == -2.9
    assert updated.rg_track_peak == 0.988831
    assert updated.rg_album_peak == 1.000001
    assert updated.loudness_lufs == -14.2
    assert updated.enc_delay is None
    assert updated.enc_padding is None
    assert updated.leading_silence_ms == 120
    assert updated.trailing_silence_ms == 340
    assert updated.audio_analyzed_at == "2025-01-02T03:04:05+00:00"

    fetched = await db_session.get(Track, track.id)
    assert fetched is not None
    assert fetched.audio_analyzed_at == "2025-01-02T03:04:05+00:00"

    assert (
        await update_track_audio(
            db_session,
            999999,
            rg_track_gain=None,
            rg_album_gain=None,
            rg_track_peak=None,
            rg_album_peak=None,
            loudness_lufs=None,
            enc_delay=None,
            enc_padding=None,
            leading_silence_ms=None,
            trailing_silence_ms=None,
            audio_analyzed_at="now",
        )
        is None
    )


@pytest.mark.asyncio
async def test_update_track_album_gain_keeps_track_columns(db_session: AsyncSession):
    """update_track_album_gain refreshes only the album columns."""
    request = await create_request(db_session, telegram_user_id=5, source_type="text")
    (track,) = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [{"title": "Airbag", "track_number": 1, "file_path": "/music/a/01.flac"}],
    )
    await update_track_audio(
        db_session,
        track.id,
        rg_track_gain=-3.8,
        rg_album_gain=None,
        rg_track_peak=0.9,
        rg_album_peak=None,
        loudness_lufs=-14.2,
        enc_delay=None,
        enc_padding=None,
        leading_silence_ms=10,
        trailing_silence_ms=20,
        audio_analyzed_at="2025-01-02T03:04:05+00:00",
    )

    updated = await update_track_album_gain(
        db_session, track.id, rg_album_gain=-2.5, rg_album_peak=0.95
    )

    assert updated is not None
    assert updated.rg_album_gain == -2.5
    assert updated.rg_album_peak == 0.95
    assert updated.rg_track_gain == -3.8
    assert updated.audio_analyzed_at == "2025-01-02T03:04:05+00:00"
    assert (
        await update_track_album_gain(
            db_session, 999999, rg_album_gain=0.0, rg_album_peak=1.0
        )
        is None
    )


@pytest.mark.asyncio
async def test_update_request_gapless_round_trip(db_session: AsyncSession):
    """update_request_gapless writes 1/0/None classifications."""
    request = await create_request(db_session, telegram_user_id=6, source_type="text")
    assert request.gapless_verified is None

    updated = await update_request_gapless(db_session, request.id, 1)
    assert updated is not None and updated.gapless_verified == 1

    updated = await update_request_gapless(db_session, request.id, 0)
    assert updated is not None and updated.gapless_verified == 0

    assert await update_request_gapless(db_session, "missing", 1) is None


@pytest.mark.asyncio
async def test_list_request_ids_missing_audio_filters(db_session: AsyncSession):
    """Requests with a file-backed, unanalyzed track; distinct, by id."""
    request = await create_request(db_session, telegram_user_id=5, source_type="text")
    tracks = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": "Analyzed",
                "track_number": 1,
                "file_path": "/music/A/01.flac",
            },
            {
                "title": "Pending",
                "track_number": 2,
                "file_path": "/music/A/02.flac",
            },
            {"title": "No File", "track_number": 3},
        ],
    )
    await update_track_audio(
        db_session,
        tracks[0].id,
        rg_track_gain=-1.0,
        rg_album_gain=-1.0,
        rg_track_peak=0.5,
        rg_album_peak=0.5,
        loudness_lufs=-14.0,
        enc_delay=None,
        enc_padding=None,
        leading_silence_ms=0,
        trailing_silence_ms=0,
        audio_analyzed_at="2025-01-02T00:00:00+00:00",
    )

    assert await list_request_ids_missing_audio(db_session, force=False) == [request.id]
    assert await list_request_ids_missing_audio(db_session, force=True) == [request.id]
    await update_track_audio(
        db_session,
        tracks[1].id,
        rg_track_gain=-1.0,
        rg_album_gain=-1.0,
        rg_track_peak=0.5,
        rg_album_peak=0.5,
        loudness_lufs=-14.0,
        enc_delay=None,
        enc_padding=None,
        leading_silence_ms=0,
        trailing_silence_ms=0,
        audio_analyzed_at="2025-01-02T00:00:00+00:00",
    )
    assert await list_request_ids_missing_audio(db_session, force=False) == []

    other = await create_request(db_session, telegram_user_id=6, source_type="text")
    await upsert_tracks_from_webhook(
        db_session,
        other.id,
        [{"title": "Other", "track_number": 1, "file_path": "/music/B/01.flac"}],
    )
    assert await list_request_ids_missing_audio(db_session, force=False) == [other.id]
    assert await list_request_ids_missing_audio(db_session, force=True) == sorted(
        [request.id, other.id]
    )


@pytest.mark.asyncio
async def test_upsert_never_stores_an_empty_title(db_session: AsyncSession):
    """An import can omit a title: the row keeps a usable, non-null one."""
    request = await create_request(db_session, 42, "link")
    created = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [
            {
                "title": None,
                "track_number": 1,
                "file_path": "/music/A/B/01 - Airbag.flac",
            },
            {"title": "  ", "track_number": 2},
            {"track_number": None},
        ],
    )
    assert [track.title for track in created] == [
        "01 - Airbag",
        "Track 2",
        "Unknown track",
    ]

    renamed = await upsert_tracks_from_webhook(
        db_session,
        request.id,
        [{"title": None, "file_path": "/music/A/B/01 - Airbag.flac"}],
    )
    assert renamed[0].title == "01 - Airbag"


def test_json_columns_keep_non_ascii_text_readable() -> None:
    assert store_json(["Мещера", "Meschera"]) == '["Мещера", "Meschera"]'
    assert engine.dialect._json_serializer is store_json
