"""The page of one track: Navidrome's facts joined with the track row."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import Request, Track
from app.library.album_quality import AlbumQualityIndex
from app.library.service import LibraryService
from app.library.track_page import TrackPageService

OWNER = 7
MUSIC = Path("/data/music")
Factory = async_sessionmaker[AsyncSession]


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'tracks.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class _Navidrome:
    song = {
        "id": "s1",
        "title": "First",
        "artist": "Band feat. Guest",
        "artistId": "ar-1",
        "album": "One",
        "albumId": "al-1",
        "track": 1,
        "duration": 200,
        "suffix": "flac",
        "bitDepth": 16,
        "samplingRate": 44100,
        "bitRate": 900,
        "coverArt": "mf-1",
    }

    async def get_song(self, _song_id: str) -> dict[str, Any]:
        return self.song

    async def get_album(self, _album_id: str) -> dict[str, Any]:
        return {"id": "al-1", "name": "One", "artist": "Band", "song": [self.song]}


async def _add(factory: Factory, user: int = OWNER, **track: Any) -> tuple[str, int]:
    async with factory() as session:
        request = Request(
            telegram_user_id=user,
            source_type="library",
            status="completed",
            artist_name="Band",
            album_name="One",
            audio_quality="FLAC 24/96",
            gapless_verified=1,
        )
        session.add(request)
        await session.flush()
        row = Track(request_id=request.id, title="First", track_number=1, **track)
        session.add(row)
        await session.commit()
        return request.id, row.id


async def _describe(service: TrackPageService, user: int) -> dict[str, Any]:
    return await service.describe(await service.find("s1", user))


def _service(factory: Factory, read_range: Any = lambda _path: None) -> Any:
    library = LibraryService(_Navidrome(), AlbumQualityIndex(factory))  # type: ignore[arg-type]
    return TrackPageService(library, factory, MUSIC, read_range=read_range)


async def test_an_analyzed_track(factory: Factory) -> None:
    request_id, _ = await _add(
        factory,
        codec="flac",
        bit_depth=24,
        sample_rate=96000,
        audio_analyzed_at="2026-12-01",
        loudness_lufs=-9.8,
        loudness_range_lu=6.1,
        rg_track_gain=-8.2,
        lyrics_status="translated",
    )

    page = await _describe(_service(factory), OWNER)

    assert page["request_id"] == request_id
    assert (page["title"], page["album_id"], page["cover_art_id"]) == (
        "First",
        "al-1",
        "mf-1",
    )
    assert (page["format"], page["lossy"]) == ("FLAC 24/96", False)
    assert page["lyrics_status"] == "translated"
    sound = page["sound"]
    assert (sound["state"], sound["gapless"]) == ("analyzed", True)
    assert (sound["loudness_lufs"], sound["loudness_range_lu"]) == (-9.8, 6.1)
    # what the row does not know, Navidrome does
    assert (sound["bit_depth"], sound["bitrate_kbps"]) == (24, 900)


async def test_somebody_else_reads_everything_but_the_request(factory: Factory) -> None:
    await _add(factory, audio_analyzed_at="2026-12-01", loudness_lufs=-9.8)

    page = await _describe(_service(factory), 8)

    assert page["request_id"] is None
    assert page["sound"]["loudness_lufs"] == -9.8
    assert page["sound"]["gapless"] is True


async def test_the_range_of_an_earlier_analysis_is_read_once(factory: Factory) -> None:
    _, track_id = await _add(
        factory, audio_analyzed_at="2026-12-01", file_path="/data/music/a.flac"
    )
    asked: list[str] = []

    def read_range(path: str) -> float:
        asked.append(path)
        return 7.5

    service = _service(factory, read_range)
    for _ in range(2):
        page = await _describe(service, OWNER)
        assert page["sound"]["loudness_range_lu"] == 7.5

    assert asked == ["/data/music/a.flac"]
    async with factory() as session:
        assert (await session.get(Track, track_id)).loudness_range_lu == 7.5


async def test_a_track_waiting_for_its_analysis(factory: Factory) -> None:
    await _add(factory)
    sound = (await _describe(_service(factory), OWNER))["sound"]
    assert (sound["state"], sound["sample_rate"]) == ("pending", 44100)


async def test_a_track_no_request_knows(factory: Factory) -> None:
    page = await _describe(_service(factory), OWNER)
    assert (page["format"], page["request_id"], page["lyrics_status"]) == (
        "FLAC 16/44.1",
        None,
        None,
    )
    assert (page["sound"]["state"], page["sound"]["gapless"]) == ("unknown", None)


async def test_the_lyrics_are_read_by_everybody(
    factory: Factory, tmp_path: Any
) -> None:
    lyrics = tmp_path / "a.lrc"
    lyrics.write_text("[00:01.00] Hello / Привет\n", encoding="utf-8")
    await _add(
        factory,
        lyrics_file_path=str(lyrics),
        lyrics_status="translated",
        source_language="en",
    )
    service = _service(factory)
    service._music_dir = tmp_path

    found = await service.lyrics("s1")
    assert len(found.pop("version")) == 16
    line = {"time_ms": 1000, "text": "Hello", "translation": "Привет", "index": 0}
    assert found == {
        "status": "translated",
        "kind": "synced",
        "source_language": "en",
        "lines": [line],
        "bilingual": True,
        "editable": True,
        "edited": False,
    }


async def test_no_lyrics_is_an_answer(factory: Factory) -> None:
    nobody = {
        "status": None,
        "kind": None,
        "source_language": None,
        "lines": [],
        "version": None,
        "bilingual": False,
        "editable": False,
        "edited": False,
    }
    assert await _service(factory).lyrics("s1") == nobody
    await _add(factory, lyrics_status="not_found")
    assert await _service(factory).lyrics("s1") == {**nobody, "status": "not_found"}
