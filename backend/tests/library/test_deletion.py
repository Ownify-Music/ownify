"""Deleting from the library: files first, rows after, requests stay."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.task_manager import TaskManager
from app.db.base import Base
from app.db.models import Request, Track
from app.library.album_quality import AlbumQualityIndex
from app.library.deletion import (
    Deletion,
    DeletionRefusedError,
    LibraryDeletion,
    remove_library_files,
)
from app.library.service import LibraryService

OWNER, FRIEND = 1, 2
Factory = async_sessionmaker[AsyncSession]


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'library.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def music(tmp_path: Path) -> Path:
    folder = tmp_path / "music" / "Band" / "One"
    folder.mkdir(parents=True)
    for name in ("01 - First.flac", "02 - Second.flac"):
        (folder / name).write_bytes(b"x" * 100)
    (folder / "01 - First.lrc").write_text("[00:01.00]La")
    (folder / "cover.jpg").write_bytes(b"c")
    return tmp_path / "music"


class _Navidrome:
    scans = 0
    songs = [
        {"id": f"s{n}", "title": title, "artist": "Band", "albumId": "al", "track": n}
        for n, title in enumerate(("First", "Second", "Unknown"), 1)
    ]

    async def get_song(self, song_id: str) -> dict[str, Any]:
        return next(song for song in self.songs if song["id"] == song_id)

    async def get_album(self, _album_id: str) -> dict[str, Any]:
        return {"id": "al", "name": "One", "artist": "Band", "song": self.songs}

    async def now(self) -> None:
        self.scans += 1


async def _request(
    factory: Factory, music: Path, user: int = OWNER, **values: Any
) -> str:
    folder = music / "Band" / "One"
    async with factory() as session:
        request = Request(
            **{
                "telegram_user_id": user,
                "source_type": "library",
                "status": "completed",
                "artist_name": "Band",
                "album_name": "One",
                "audio_quality": "FLAC 16/44.1",
                "gapless_verified": 1,
                **values,
            }
        )
        request.tracks = [
            Track(
                title=title,
                track_number=n,
                codec="flac",
                bit_depth=16,
                sample_rate=44100,
                file_path=str(folder / f"{n:02d} - {title}.flac"),
            )
            for n, title in enumerate(("First", "Second"), 1)
        ]
        session.add(request)
        await session.commit()
        return request.id


def _deletion(factory: Factory, music: Path, **options: Any) -> LibraryDeletion:
    navidrome = options.pop("navidrome", _Navidrome())
    return LibraryDeletion(
        LibraryService(navidrome, AlbumQualityIndex(factory)),
        factory,
        music,
        navidrome,
        options.pop("tasks", TaskManager()),
        is_admin=lambda user: user == OWNER,
        **options,
    )


async def _rows(factory: Factory, kind: Any) -> list[Any]:
    async with factory() as session:
        return list(await session.scalars(select(kind)))


async def test_an_album_goes_with_everything_it_brought(
    factory: Factory, music: Path
) -> None:
    await _request(factory, music)
    # a second request of the same files
    await _request(factory, music)
    navidrome = _Navidrome()
    told: list[Deletion] = []

    async def hook(deletion: Deletion) -> None:
        assert (music / "Band" / "One" / "01 - First.flac").exists()
        told.append(deletion)

    service = _deletion(factory, music, navidrome=navidrome, hooks=[hook])

    preview = await service.preview(["al"], [], OWNER)
    assert (preview["tracks"], preview["free_bytes"]) == (2, 200)
    assert preview["unknown_tracks"] == 1
    assert preview["items"][0]["title"] == "One"

    done = await service.delete(["al"], [], OWNER)
    assert (done["tracks"], done["failed"]) == (2, [])
    assert list(music.iterdir()) == []
    assert await _rows(factory, Track) == []
    requests = await _rows(factory, Request)
    assert len(requests) == 2
    assert all(row.deleted_at and row.audio_quality is None for row in requests)
    assert len(told[0].request_ids) == 2
    assert navidrome.scans == 1
    # nothing is left to delete
    with pytest.raises(DeletionRefusedError, match="not_registered"):
        await service.delete(["al"], [], OWNER)


async def test_one_track_leaves_the_others(factory: Factory, music: Path) -> None:
    await _request(factory, music)
    await _deletion(factory, music).delete([], ["s1"], OWNER)

    folder = music / "Band" / "One"
    assert sorted(path.name for path in folder.iterdir()) == [
        "02 - Second.flac",
        "cover.jpg",
    ]
    (request,) = await _rows(factory, Request)
    assert (request.deleted_at, request.audio_quality) == (None, "FLAC 16/44.1")
    assert request.gapless_verified is None
    assert [row.title for row in await _rows(factory, Track)] == ["Second"]


async def test_only_the_owner_deletes_what_others_requested(
    factory: Factory, music: Path
) -> None:
    await _request(factory, music, user=FRIEND, source_type="link")
    service = _deletion(factory, music)
    assert (await service.preview(["al"], [], FRIEND))["requested_by_others"] is False
    assert (await service.preview(["al"], [], OWNER))["requested_by_others"] is True
    await _request(factory, music, user=OWNER)
    with pytest.raises(DeletionRefusedError, match="not_allowed"):
        await service.preview(["al"], [], FRIEND)


async def test_what_a_scan_found_is_not_the_scanners(
    factory: Factory, music: Path
) -> None:
    await _request(factory, music, user=FRIEND)  # as scans registered it once
    service = _deletion(factory, music)
    with pytest.raises(DeletionRefusedError, match="not_allowed"):
        await service.delete(["al"], [], FRIEND)
    assert (music / "Band" / "One" / "01 - First.flac").exists()


@pytest.mark.parametrize("status", ["processing_lyrics", "queued"])
async def test_a_busy_album_stays(factory: Factory, music: Path, status: str) -> None:
    await _request(factory, music, status=status)
    with pytest.raises(DeletionRefusedError, match="busy"):
        await _deletion(factory, music).delete(["al"], [], OWNER)
    assert (music / "Band" / "One" / "01 - First.flac").exists()


async def test_a_running_audio_task_keeps_the_album(
    factory: Factory, music: Path
) -> None:
    request_id = await _request(factory, music)

    class _Tasks:
        def is_running(self, name: str) -> bool:
            return name == f"audio:{request_id}"

    with pytest.raises(DeletionRefusedError, match="busy"):
        await _deletion(factory, music, tasks=_Tasks()).delete(["al"], [], OWNER)


async def test_a_file_that_stays_keeps_its_row(
    factory: Factory, music: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _request(factory, music)
    unlink = Path.unlink

    def refuse(self: Path, missing_ok: bool = False) -> None:
        if self.name.startswith("02"):
            raise PermissionError("busy")
        unlink(self, missing_ok)

    monkeypatch.setattr(Path, "unlink", refuse)
    done = await _deletion(factory, music).delete(["al"], [], OWNER)
    assert done["failed"] == ["Second"]
    assert [row.title for row in await _rows(factory, Track)] == ["Second"]


async def test_a_failing_hook_stops_nothing(factory: Factory, music: Path) -> None:
    await _request(factory, music)

    async def hook(_deletion: Deletion) -> None:
        raise RuntimeError("down")

    done = await _deletion(factory, music, hooks=[hook]).delete(["al"], [], OWNER)
    assert done["tracks"] == 2


async def test_by_a_request(factory: Factory, music: Path) -> None:
    request_id = await _request(factory, music)
    service = _deletion(factory, music)
    preview = await service.preview_request(request_id, OWNER)
    assert (preview["items"][0]["kind"], preview["tracks"]) == ("album", 2)
    assert (await service.delete_request(request_id, OWNER))["tracks"] == 2
    with pytest.raises(DeletionRefusedError, match="not_registered"):
        await service.preview_request(request_id, OWNER)


async def test_space_another_link_holds(factory: Factory, music: Path) -> None:
    await _request(factory, music)
    first = music / "Band" / "One" / "01 - First.flac"
    os.link(first, music.parent / "elsewhere.flac")
    preview = await _deletion(factory, music).preview(["al"], [], OWNER)
    assert (preview["free_bytes"], preview["shared_bytes"]) == (100, 100)


def test_files_outside_the_library_stay(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    outside = tmp_path / "other.flac"
    outside.write_bytes(b"x")
    tricky = music / ".." / "other.flac"
    assert remove_library_files([str(outside), str(tricky)], music) == set()
    assert outside.exists()


def test_what_a_folder_keeps(tmp_path: Path) -> None:
    music = tmp_path / "music"
    discs = [music / "Band" / "Two" / f"CD{n}" for n in (1, 2)]
    for disc in discs:
        disc.mkdir(parents=True)
        (disc / "01.flac").write_bytes(b"x")
    (music / "Band" / "Two" / "cover.png").write_bytes(b"c")
    (discs[1] / "notes.pdf").write_bytes(b"p")

    remove_library_files([str(discs[0] / "01.flac")], music)
    # the album still has music, so its cover stays
    assert not discs[0].exists()
    assert (music / "Band" / "Two" / "cover.png").exists()

    remove_library_files([str(discs[1] / "01.flac")], music)
    # an unknown file keeps its folder
    assert [path.name for path in discs[1].iterdir()] == ["notes.pdf"]


def test_a_lyrics_file_two_formats_share(tmp_path: Path) -> None:
    music = tmp_path / "music" / "Band"
    music.mkdir(parents=True)
    for name in ("01.mp3", "01.flac", "01.lrc"):
        (music / name).write_bytes(b"x")
    remove_library_files([str(music / "01.mp3")], tmp_path / "music")
    assert sorted(path.name for path in music.iterdir()) == ["01.flac", "01.lrc"]


def test_what_is_sung_along_goes_with_its_track(tmp_path: Path) -> None:
    music = tmp_path / "music" / "Band"
    music.mkdir(parents=True)
    copy = "01 [Instrumental]"
    for name in ("01.flac", "01.lrc", "01.elrc", f"{copy}.flac", f"{copy}.elrc"):
        (music / name).write_bytes(b"x")
    # not a copy of anything
    (music / "02 [Instrumental].flac").write_bytes(b"x")
    remove_library_files([str(music / "01.flac")], tmp_path / "music")
    assert [path.name for path in music.iterdir()] == ["02 [Instrumental].flac"]
