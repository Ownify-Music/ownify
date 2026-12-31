"""What the bot is told about a lyrics run."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.lyrics.runs import (
    LRC,
    LRC_JA,
    FakeLyricsProvider,
    FakeNotifier,
    FakeTranslator,
    album_dir,
    create_request_with_tracks,
    fetch_request,
    fetch_tracks,
    make_service,
    make_track,
    synced,
)

import app.db.models  # noqa: F401
from app.db.models import Request
from app.db.repository import (
    commit_lyrics_reset,
    create_request,
    reset_track_for_retry,
    update_request_resolution,
)


async def _reset_track_for_retry(
    session_factory: async_sessionmaker[AsyncSession],
    request_id: str,
    title: str,
) -> int:
    """Reset one track the way the retry endpoint does; return its id."""
    tracks = await fetch_tracks(session_factory, request_id)
    track = next(track for track in tracks if track.title == title)
    async with session_factory() as session:
        reset = await reset_track_for_retry(session, track.id, force=False)
        assert reset is not None
        await commit_lyrics_reset(session, reset)
    return track.id


@pytest.mark.asyncio
async def test_lyrics_payloads_carry_card_coordinates(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Coordinates stored at intake are echoed in lyrics_started/lyrics_completed."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
        telegram_chat_id=555,
        telegram_message_id=777,
    )

    await service.process_album_lyrics(request_id)

    assert len(notifier.started_calls) == 1
    started_payload = notifier.started_calls[0]["payload"]
    assert started_payload["telegram_chat_id"] == 555
    assert started_payload["telegram_message_id"] == 777

    assert len(notifier.calls) == 1
    completed_payload = notifier.calls[0]["payload"]
    assert completed_payload["telegram_chat_id"] == 555
    assert completed_payload["telegram_message_id"] == 777


@pytest.mark.asyncio
async def test_lyrics_payloads_coordinates_nullable_when_absent(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Requests without a card carry null coordinates in every lyrics payload."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    started_payload = notifier.started_calls[0]["payload"]
    assert "telegram_chat_id" in started_payload
    assert "telegram_message_id" in started_payload
    assert started_payload["telegram_chat_id"] is None
    assert started_payload["telegram_message_id"] is None

    completed_payload = notifier.calls[0]["payload"]
    assert "telegram_chat_id" in completed_payload
    assert "telegram_message_id" in completed_payload
    assert completed_payload["telegram_chat_id"] is None
    assert completed_payload["telegram_message_id"] is None


@pytest.mark.asyncio
async def test_silent_child_suppresses_all_lyrics_notifications(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A playlist child (parent_request_id set) never notifies individually.

    The pipeline still runs: tracks are processed, statuses are persisted,
    and the request lands on a terminal status — only the notification sends
    (lyrics_started + lyrics_completed) are suppressed.
    """
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    async with session_factory() as session:
        request = await create_request(
            session,
            42,
            "link",
            "https://music.example/album/x",
            parent_request_id="parent123",
        )
        await update_request_resolution(session, request.id, "Radiohead", "OK Computer")
        make_track(
            session,
            request.id,
            title="Airbag",
            track_number=1,
            file_path=os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
        )
        await session.commit()
        request_id = request.id

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"  # pipeline ran normally

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "translated"
    assert tracks[0].lyrics_kind == "synced"

    assert notifier.started_calls == []  # lyrics_started suppressed
    assert notifier.calls == []  # lyrics_completed suppressed


@pytest.mark.asyncio
async def test_single_track_retry_emits_track_retried(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A one-track run reports that track (and its outcome) instead of counts."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Submarine": synced(LRC)}
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Submarine",
                "file_path": os.path.join(album_dir(music_dir), "02 - Submarine.flac"),
                "lyrics_status": "not_found",
            },
        ],
        telegram_chat_id=555,
        telegram_message_id=777,
    )

    track_id = await _reset_track_for_retry(session_factory, request_id, "Submarine")
    await service.process_album_lyrics(
        request_id, is_retranslate=True, single_track_id=track_id
    )

    tracks = {
        track.title: track for track in await fetch_tracks(session_factory, request_id)
    }
    assert tracks["Submarine"].lyrics_status == "translated"

    # Exactly one closing envelope, and it is the per-track one.
    assert len(notifier.calls) == 1
    call = notifier.calls[0]
    assert call["notification_type"] == "lyrics_track_retried"
    assert call["request_id"] == request_id
    assert call["telegram_user_id"] == 42
    assert call["payload"] == {
        "artist_name": "Radiohead",
        "album_name": "OK Computer",
        "track_number": 2,
        "track_title": "Submarine",
        "lyrics_status": "translated",
        "retranslate": True,
        "telegram_chat_id": 555,
        "telegram_message_id": 777,
    }


@pytest.mark.asyncio
async def test_single_track_retry_reports_the_every_outcome(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """The payload carries whatever status the retry produced, not ``pending``."""
    music_dir = str(tmp_path)
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=FakeLyricsProvider(results_by_title={}),
        notifier=notifier,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
                "lyrics_status": "not_found",
            }
        ],
    )

    track_id = await _reset_track_for_retry(session_factory, request_id, "Airbag")
    await service.process_album_lyrics(
        request_id, is_retranslate=True, single_track_id=track_id
    )

    assert len(notifier.calls) == 1
    call = notifier.calls[0]
    assert call["notification_type"] == "lyrics_track_retried"
    assert call["payload"]["lyrics_status"] == "not_found"
    assert call["payload"]["track_number"] == 1
    assert call["payload"]["telegram_chat_id"] is None
    assert call["payload"]["telegram_message_id"] is None


@pytest.mark.asyncio
async def test_album_run_still_emits_lyrics_completed(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Without the single-track marker the album summary stays the envelope."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Submarine": synced(LRC)}
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Submarine",
                "file_path": os.path.join(album_dir(music_dir), "02 - Submarine.flac"),
                "lyrics_status": "not_found",
            },
        ],
    )

    track_id = await _reset_track_for_retry(session_factory, request_id, "Submarine")
    await service.process_album_lyrics(request_id, is_retranslate=True)
    assert track_id  # the reset is what a selective retranslate would have done

    assert len(notifier.calls) == 1
    call = notifier.calls[0]
    assert call["notification_type"] == "lyrics_completed"
    payload = call["payload"]
    assert payload["retranslate"] is True
    assert payload["total_tracks"] == 2
    assert payload["translated_tracks"] == 2
    assert payload["status"] == "completed"


@pytest.mark.asyncio
async def test_single_track_retry_falls_back_when_track_vanished(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A missing track row degrades to the album summary instead of silence."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(
        request_id, is_retranslate=True, single_track_id=999_999
    )

    assert len(notifier.calls) == 1
    assert notifier.calls[0]["notification_type"] == "lyrics_completed"


@pytest.mark.asyncio
async def test_silent_child_suppresses_track_retried_notification(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A playlist child retry stays silent like every other child notification."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    async with session_factory() as session:
        request = await create_request(
            session,
            42,
            "link",
            "https://music.example/album/x",
            parent_request_id="parent123",
        )
        await update_request_resolution(session, request.id, "Radiohead", "OK Computer")
        track = make_track(
            session,
            request.id,
            title="Airbag",
            track_number=1,
            file_path=os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            lyrics_status="not_found",
        )
        await session.commit()
        request_id = request.id
        track_id = track.id

    track_id = await _reset_track_for_retry(session_factory, request_id, "Airbag")

    await service.process_album_lyrics(
        request_id, is_retranslate=True, single_track_id=track_id
    )

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "translated"  # the pipeline still ran
    assert notifier.started_calls == []  # lyrics_started suppressed
    assert notifier.calls == []  # lyrics_track_retried suppressed


async def test_without_a_track_lister_no_album_track_is_missing(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    """Only an extension that lists the album can say a track is missing."""
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)}),
        notifier=notifier,
    )
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - A.flac"),
            }
        ],
    )
    async with session_factory() as session:
        row = await session.get(Request, request_id)
        assert row is not None
        row.expected_tracks = 5
        await session.commit()

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request.status == "completed"
    assert notifier.calls[-1]["payload"]["missing_tracks"] == 0


async def test_a_first_run_says_whether_the_artist_is_known(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    asked: list[str | None] = []

    async def artist_known(name: str | None) -> bool:
        asked.append(name)
        return True

    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)}),
        notifier=notifier,
        artist_known=artist_known,
    )
    path = os.path.join(album_dir(str(tmp_path)), "01 - A.flac")
    request_id = await create_request_with_tracks(
        session_factory, tracks=[{"title": "Airbag", "file_path": path}]
    )

    await service.process_album_lyrics(request_id)
    assert notifier.calls[-1]["payload"]["artist_known"] is True
    async with session_factory() as session:
        row = await session.get(Request, request_id)
        assert row is not None
        row.status = "processing_lyrics"
        await session.commit()
    await service.process_album_lyrics(request_id, is_retranslate=True)
    assert notifier.calls[-1]["payload"]["artist_known"] is False
    assert asked == ["Radiohead"]


async def test_extensions_add_their_fields_to_lyrics_completed(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    # an extension's field: its contract fragment is not part of the core's
    notifier = FakeNotifier(check_contract=False)
    service = make_service(
        session_factory,
        provider=FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)}),
        notifier=notifier,
        completed_fields=[lambda row: {"extra_field": row.artist_name}],
    )
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - A.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    payload = notifier.calls[-1]["payload"]
    assert payload["extra_field"] == "Radiohead"
    assert payload["status"] == "completed"


@pytest.mark.parametrize("override", ["jp", "JP", "ja"])
@pytest.mark.asyncio
async def test_japanese_target_given_as_jp_skips_japanese_lyrics(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    override: str,
) -> None:
    """A "jp" target (old picker button, config typo) matches detected "ja"."""
    monkeypatch.setattr("app.lyrics.track_lyrics.detect_language", lambda _text: "ja")
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
    )
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(
        request_id, overrides={"target_language": override}
    )

    assert translator.synced_calls == []
    track = (await fetch_tracks(session_factory, request_id))[0]
    assert track.lyrics_status == "translated"
