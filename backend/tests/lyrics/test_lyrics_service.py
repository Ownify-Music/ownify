"""A lyrics run from the tracks of a request to its files and status."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.lyrics.runs import (
    LRC,
    LRC_RU,
    PLAIN,
    PLAIN_RU,
    FakeLyricsProvider,
    FakeNavidrome,
    FakeNotifier,
    FakeTranslator,
    album_dir,
    create_request_with_tracks,
    fetch_request,
    fetch_tracks,
    make_service,
    plain,
    read,
    synced,
)

import app.db.models  # noqa: F401
from app.db.models import Track
from app.db.repository import (
    update_request_status,
)
from app.lyrics.lyrics_provider import LyricsResult


@pytest.mark.asyncio
async def test_happy_path_all_tracks_translated(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Paranoid Android": synced(LRC)}
    )
    translator = FakeTranslator()
    navidrome = FakeNavidrome()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        navidrome=navidrome,
        notifier=notifier,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Paranoid Android.flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    tracks = await fetch_tracks(session_factory, request_id)
    assert len(tracks) == 2
    for track in tracks:
        assert track.lyrics_status == "translated"
        assert track.lyrics_kind == "synced"
        assert track.lyrics_file_path is not None
        assert track.lyrics_file_path.endswith(".ttml")
        if track.lyrics_file_path:
            assert os.path.exists(track.lyrics_file_path)

    assert navidrome.scan_calls == 1
    assert len(notifier.calls) == 1
    call = notifier.calls[0]
    assert call["notification_type"] == "lyrics_completed"
    assert call["telegram_user_id"] == 42
    payload = call["payload"]
    assert payload["status"] == "completed"
    assert payload["total_tracks"] == 2
    assert payload["translated_tracks"] == 2
    assert payload["not_found_tracks"] == 0
    assert payload["failed_tracks"] == 0
    assert payload["instrumental_tracks"] == 0
    assert payload["synced_tracks"] == 2
    assert payload["plain_tracks"] == 0
    assert payload["retranslate"] is False
    assert (payload["audio_quality"], payload["lossy"]) == (None, False)

    written = os.path.join(album_dir(music_dir), "01 - Airbag.ttml")
    assert read(written) == LRC_RU

    assert provider.calls[0][0] == "Radiohead"
    assert len(translator.synced_calls) == 2


class _ExplodingProvider(FakeLyricsProvider):
    """Provider stub that crashes for one title (an unexpected provider error)."""

    def __init__(self, crash_title: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.crash_title = crash_title

    async def get_best(
        self,
        artist: str,
        track: str,
        album: str,
        duration: Any,
        source: tuple[str, str] | None = None,
        **_options: Any,
    ) -> LyricsResult | None:
        if track == self.crash_title:
            raise RuntimeError("provider exploded")
        return await super().get_best(artist, track, album, duration)


async def _two_track_request(
    session_factory: async_sessionmaker[AsyncSession], music_dir: str
) -> str:
    return await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Paranoid Android.flac"
                ),
            },
        ],
    )


@pytest.mark.asyncio
async def test_unwritable_lyrics_file_fails_only_that_track(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """An OSError while writing one file marks that track failed; the album finishes."""
    music_dir = str(tmp_path)
    # A directory where the file must go makes the atomic replace fail with an
    # OSError. A retranslate run skips the on-disk adoption that would
    # otherwise treat that path as existing lyrics.
    os.makedirs(os.path.join(album_dir(music_dir), "01 - Airbag.ttml"))
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Paranoid Android": synced(LRC)}
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)
    request_id = await _two_track_request(session_factory, music_dir)

    await service.process_album_lyrics(request_id, is_retranslate=True)

    statuses = {
        track.title: track.lyrics_status
        for track in await fetch_tracks(session_factory, request_id)
    }
    assert statuses == {"Airbag": "failed", "Paranoid Android": "translated"}
    request = await fetch_request(session_factory, request_id)
    assert request is not None and request.status == "completed_partial"
    assert [call["notification_type"] for call in notifier.calls] == [
        "lyrics_completed"
    ]
    assert notifier.calls[0]["payload"]["failed_tracks"] == 1
    assert notifier.calls[0]["payload"]["translated_tracks"] == 1


@pytest.mark.asyncio
async def test_unexpected_provider_error_fails_only_that_track(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = _ExplodingProvider(
        "Airbag",
        results_by_title={"Paranoid Android": synced(LRC)},
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)
    request_id = await _two_track_request(session_factory, music_dir)

    await service.process_album_lyrics(request_id)

    statuses = {
        track.title: track.lyrics_status
        for track in await fetch_tracks(session_factory, request_id)
    }
    assert statuses == {"Airbag": "failed", "Paranoid Android": "translated"}
    request = await fetch_request(session_factory, request_id)
    assert request is not None and request.status == "completed_partial"
    assert notifier.calls[0]["notification_type"] == "lyrics_completed"


@pytest.mark.asyncio
async def test_plain_fallback_writes_txt(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Karma Police": plain(PLAIN)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Karma Police",
                "file_path": os.path.join(
                    album_dir(music_dir), "03 - Karma Police.flac"
                ),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    tracks = await fetch_tracks(session_factory, request_id)
    track = tracks[0]
    assert track.lyrics_status == "translated"
    assert track.lyrics_kind == "plain"
    txt_path = os.path.join(album_dir(music_dir), "03 - Karma Police.txt")
    assert track.lyrics_file_path == txt_path
    assert read(txt_path) == PLAIN_RU

    assert len(translator.plain_calls) == 1
    assert translator.synced_calls == []

    payload = notifier.calls[0]["payload"]
    assert payload["synced_tracks"] == 0
    assert payload["plain_tracks"] == 1
    assert payload["translated_tracks"] == 1


@pytest.mark.asyncio
async def test_mixed_synced_and_plain(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Karma Police": plain(PLAIN)}
    )
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Karma Police",
                "file_path": os.path.join(
                    album_dir(music_dir), "03 - Karma Police.flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    tracks = await fetch_tracks(session_factory, request_id)
    kinds = {track.title: track.lyrics_kind for track in tracks}
    assert kinds == {"Airbag": "synced", "Karma Police": "plain"}

    lyrics_path = os.path.join(album_dir(music_dir), "01 - Airbag.ttml")
    txt_path = os.path.join(album_dir(music_dir), "03 - Karma Police.txt")
    assert read(lyrics_path) == LRC_RU
    assert read(txt_path) == PLAIN_RU

    assert len(translator.synced_calls) == 1
    assert len(translator.plain_calls) == 1

    payload = notifier.calls[0]["payload"]
    assert payload["total_tracks"] == 2
    assert payload["translated_tracks"] == 2
    assert payload["synced_tracks"] == 1
    assert payload["plain_tracks"] == 1


@pytest.mark.asyncio
async def test_partial_one_track_not_found(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Missing": None}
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
                "title": "Missing",
                "file_path": os.path.join(album_dir(music_dir), "02 - Missing.flac"),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed_partial"

    tracks = await fetch_tracks(session_factory, request_id)
    statuses = {track.title: track.lyrics_status for track in tracks}
    kinds = {track.title: track.lyrics_kind for track in tracks}
    paths = {track.title: track.lyrics_file_path for track in tracks}
    assert statuses["Airbag"] == "translated"
    assert statuses["Missing"] == "not_found"
    assert kinds["Airbag"] == "synced"
    assert kinds["Missing"] is None
    assert paths["Missing"] is None

    assert len(notifier.calls) == 1
    payload = notifier.calls[0]["payload"]
    assert payload["status"] == "completed_partial"
    assert payload["translated_tracks"] == 1
    assert payload["not_found_tracks"] == 1
    assert payload["failed_tracks"] == 0
    assert payload["instrumental_tracks"] == 0
    assert payload["synced_tracks"] == 1
    assert payload["plain_tracks"] == 0


@pytest.mark.asyncio
async def test_file_cleanup_on_kind_change(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    os.makedirs(album_dir(music_dir))
    stale_txt = os.path.join(album_dir(music_dir), "01 - Airbag.txt")
    with open(stale_txt, "w", encoding="utf-8") as handle:
        handle.write(PLAIN)

    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    service = make_service(session_factory, provider=provider, notifier=FakeNotifier())

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
                "lyrics_status": "pending",
                "lyrics_kind": "plain",
                "lyrics_file_path": stale_txt,
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    track = tracks[0]
    new_path = os.path.join(album_dir(music_dir), "01 - Airbag.ttml")
    assert track.lyrics_file_path == new_path
    assert track.lyrics_kind == "synced"
    assert os.path.exists(new_path)
    assert not os.path.exists(stale_txt)
    assert read(new_path) == LRC_RU


@pytest.mark.asyncio
async def test_rerun_is_idempotent(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator()
    navidrome = FakeNavidrome()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        navidrome=navidrome,
        notifier=notifier,
    )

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
    lyrics_path = os.path.join(album_dir(music_dir), "01 - Airbag.ttml")
    first_content = read(lyrics_path)
    first_status = (await fetch_tracks(session_factory, request_id))[0].lyrics_status

    # Second run (a recovery resume: the row is back in processing_lyrics):
    # the translator must not be invoked for an already-processed track.
    async with session_factory() as session:
        await update_request_status(session, request_id, "processing_lyrics")
    translator.synced_calls.clear()
    await service.process_album_lyrics(request_id)

    assert read(lyrics_path) == first_content
    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == first_status
    assert translator.synced_calls == []
    assert navidrome.scan_calls == 2


class _CancellingProvider(FakeLyricsProvider):
    """Provider stub that lets the user cancel the request mid-run."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        results_by_title: dict[str, LyricsResult | None],
    ) -> None:
        super().__init__(results_by_title)
        self._session_factory = session_factory
        self.request_id = ""

    async def get_best(
        self,
        artist: str,
        track: str,
        album: str,
        duration: Any,
        source: tuple[str, str] | None = None,
        **_options: Any,
    ) -> LyricsResult | None:
        async with self._session_factory() as session:
            await update_request_status(session, self.request_id, "cancelled")
        return await super().get_best(artist, track, album, duration)


async def test_run_for_cancelled_request_is_skipped(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - Airbag.flac"),
            }
        ],
    )
    async with session_factory() as session:
        await update_request_status(session, request_id, "cancelled")

    await service.process_album_lyrics(request_id)

    assert (await fetch_request(session_factory, request_id)).status == "cancelled"
    assert provider.calls == []
    assert notifier.started_calls == []
    assert notifier.calls == []


async def test_cancel_during_run_is_not_overwritten(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    provider = _CancellingProvider(
        session_factory, results_by_title={"Airbag": synced(LRC)}
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - Airbag.flac"),
            }
        ],
    )
    provider.request_id = request_id

    await service.process_album_lyrics(request_id)

    assert (await fetch_request(session_factory, request_id)).status == "cancelled"
    assert notifier.calls == []


@pytest.mark.asyncio
async def test_sessions_do_not_share_a_transaction(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """One session closing never rolls back another session's pending write.

    The pipeline processes tracks concurrently, each with its own sessions;
    the test database must isolate them like the production one does.
    """
    request_id = await create_request_with_tracks(
        session_factory, tracks=[{"title": "Airbag", "file_path": "/x/01.flac"}]
    )
    writer = session_factory()
    reader = session_factory()
    try:
        await writer.execute(
            update(Track)
            .where(Track.request_id == request_id)
            .values(lyrics_status="translated")
        )
        await reader.execute(select(Track.id))
        await reader.close()
        await writer.commit()
    finally:
        await writer.close()

    tracks = await fetch_tracks(session_factory, request_id)
    assert [track.lyrics_status for track in tracks] == ["translated"]


class _RecordingSourceIds:
    """Lyrics source stub giving every record a reference of its own."""

    def __init__(self) -> None:
        self.refs: list[Any] = []

    async def fetch(self, reference: tuple[str, str]) -> None:
        return None

    async def assign(self, refs: Any, records: list[dict[str, Any]]) -> int:
        self.refs.append(refs)
        for number, record in enumerate(records, start=1):
            record["source"] = ("demo", str(700 + number))
        return len(records)


@pytest.mark.asyncio
async def test_source_references_reach_the_provider_and_the_source_is_stored(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    provider = FakeLyricsProvider(
        results_by_title={
            "Airbag": LyricsResult("synced", LRC, "demo", source="demo"),
            "Paranoid Android": synced(LRC),
        }
    )
    source_ids = _RecordingSourceIds()
    service = make_service(
        session_factory, provider=provider, lyrics_sources=[source_ids]
    )
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(str(tmp_path)), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(str(tmp_path)), "02 - Paranoid Android.flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    assert source_ids.refs[0].request_type == "album"
    assert sorted(s for s in provider.sources if s) == [
        ("demo", "701"),
        ("demo", "702"),
    ]
    tracks = {t.title: t for t in await fetch_tracks(session_factory, request_id)}
    assert tracks["Airbag"].lyrics_source == "demo"
    assert tracks["Paranoid Android"].lyrics_source == "syncedlyrics"
