"""A better file takes the place of a track; a failure leaves the old one."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from mutagen.easymp4 import EasyMP4
from mutagen.flac import FLAC
from mutagen.id3 import (
    ID3,
    TALB,
    TCON,
    TDOR,
    TDRC,
    TIT2,
    TPE1,
    TPE2,
    TPOS,
    TRCK,
    TXXX,
    UFID,
)
from mutagen.mp4 import MP4
from mutagen.oggopus import OggOpus
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.audio.test_cover_embedder import JPEG, PNG
from tests.pipeline.test_file_tags_writer import make_audio, sound

from app.audio.cover_embedder import embedded_picture, write_picture
from app.db import repository
from app.db.base import Base
from app.db.models import Request, Track
from app.pipeline import file_replacer
from app.pipeline.file_replacer import (
    ReplacementError,
    remove_replaced_files,
    replace_track_file,
)
from app.pipeline.identity_tags import read_identity, write_identity

Factory = async_sessionmaker[AsyncSession]

_MB = "11111111-1111-4111-8111-111111111111"
_COMMON = {
    "title": ["Song"],
    "artist": ["Band"],
    "albumartist": ["Band"],
    "album": ["One"],
    "tracknumber": ["2"],
    "tracktotal": ["9"],
    "discnumber": ["1"],
    "date": ["1987-05-04"],
    "musicbrainz_trackid": [_MB],
    "genre": ["Rock"],
}


@pytest.fixture
async def factory(tmp_path: Any) -> AsyncIterator[Factory]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'library.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
def album(tmp_path: Path) -> Path:
    folder = tmp_path / "music" / "Band" / "One"
    folder.mkdir(parents=True)
    return folder


def _tagged(path: Path) -> Path:
    """An old file of the library, tagged the way its format does it."""
    make_audio(path)
    if path.suffix == ".mp3":
        tags = ID3()
        for frame in (
            TIT2(3, ["Song"]),
            TPE1(3, ["Band"]),
            TPE2(3, ["Band"]),
            TALB(3, ["One"]),
            TRCK(3, ["2/9"]),
            TPOS(3, ["1"]),
            TDRC(3, ["1987-05-04"]),
            TCON(3, ["Rock"]),
            UFID("http://musicbrainz.org", _MB.encode()),
        ):
            tags.add(frame)
        tags.save(path)
    elif path.suffix == ".m4a":
        audio = MP4(path)
        audio.update(
            {
                "\xa9nam": ["Song"],
                "\xa9ART": ["Band"],
                "aART": ["Band"],
                "\xa9alb": ["One"],
                "trkn": [(2, 9)],
                "disk": [(1, 0)],
                "\xa9day": ["1987-05-04"],
                "\xa9gen": ["Rock"],
            }
        )
        audio.save()
        easy = EasyMP4(path)
        easy["musicbrainz_trackid"] = [_MB]
        easy.save()
    else:
        audio = OggOpus(path)
        audio.update({**_COMMON, "tracknumber": ["2/9"]})
        del audio["tracktotal"]
        audio.save()
    return path


def _better(folder: Path, suffix: str = ".flac") -> Path:
    """The new file, with the tags of another edition."""
    folder.mkdir(exist_ok=True)
    path = make_audio(folder / "new.flac")
    audio = FLAC(path)
    audio.update(
        {
            "title": ["Song (Remastered)"],
            "artist": ["Somebody"],
            "albumartist": ["Else"],
            "album": ["One (Deluxe)"],
            "tracknumber": ["12"],
            "totaltracks": ["40"],
            "date": ["2020"],
            "version": ["Remastered"],
            "musicbrainz_albumid": ["other"],
            "encoder": ["kept"],
        }
    )
    audio.save()
    return path


async def _row(factory: Factory, path: Path, **values: Any) -> str:
    async with factory() as session:
        request = Request(
            telegram_user_id=1,
            source_type="library",
            status="completed",
            audio_quality="MP3 128",
            lossy=True,
        )
        request.tracks = [
            Track(
                title="Song",
                file_path=str(path),
                codec="mp3",
                bitrate_kbps=128,
                lossy=True,
                audio_analyzed_at="2026-01-01",
                lyrics_status="translated",
                lyrics_file_path=str(path.with_suffix(".lrc")),
                **values,
            )
        ]
        session.add(request)
        await session.commit()
        return request.id


async def _rows(factory: Factory) -> list[Track]:
    async with factory() as session:
        return list(await session.scalars(select(Track).order_by(Track.id)))


@pytest.mark.parametrize("suffix", [".mp3", ".m4a", ".opus"])
async def test_the_new_file_becomes_the_track(
    factory: Factory, tmp_path: Path, album: Path, suffix: str
) -> None:
    old = _tagged(album / f"02 - Song{suffix}")
    write_picture(str(old), JPEG, "image/jpeg")
    lyrics = old.with_suffix(".lrc")
    lyrics.write_text("[00:01.00]La")
    new = _better(tmp_path / "aside")
    linked = tmp_path / "elsewhere.flac"
    os.link(new, linked)
    others, music = linked.read_bytes(), sound(new)
    # two requests have the same file
    ids = {await _row(factory, old), await _row(factory, old)}

    done = await replace_track_file(factory, old, new, tmp_path / "music")

    target = album / "02 - Song.flac"
    assert (done.path, done.request_ids) == (target, ids)
    assert sorted(p.name for p in album.iterdir()) == [target.name, lyrics.name]
    assert read_identity(str(target)) == _COMMON
    assert FLAC(target)["encoder"] == ["kept"]
    assert embedded_picture(str(target)) == (JPEG, "image/jpeg")
    assert sound(target) == music
    assert linked.read_bytes() == others
    for row in await _rows(factory):
        assert (row.file_path, row.codec, row.lossy) == (str(target), "flac", False)
        assert row.audio_analyzed_at is None
        assert (row.lyrics_status, row.lyrics_file_path) == ("translated", str(lyrics))
    async with factory() as session:
        for request in await repository.list_requests_by_ids(session, ids):
            assert request.lossy is False
            assert request.audio_quality.startswith("FLAC")
        assert await repository.list_replaced_files(session) == []


async def test_a_file_of_the_same_name_is_replaced_at_once(
    factory: Factory, tmp_path: Path, album: Path
) -> None:
    old = _tagged(album / "02 - Song.m4a")
    write_picture(str(old), JPEG, "image/jpeg")
    new = _tagged(tmp_path / "new.m4a")
    audio = MP4(new)
    audio["\xa9nam"] = ["Another"]
    audio["\xa9gen"] = ["Pop"]
    audio.save()
    write_picture(str(new), PNG, "image/png")
    await _row(factory, old)

    done = await replace_track_file(factory, old, new, tmp_path / "music")

    assert done.path == old
    assert [p.name for p in album.iterdir()] == [old.name]
    assert old.read_bytes() == new.read_bytes()
    # its own genre and picture are as good
    assert read_identity(str(old)) == {**_COMMON, "genre": ["Pop"]}
    assert embedded_picture(str(old)) == (PNG, "image/png")


def test_every_identity_tag_goes_through_mp4(tmp_path: Path) -> None:
    source = _tagged(tmp_path / "a.mp3")
    tags = ID3(source)
    tags.add(TDOR(3, ["1986"]))
    tags.add(TXXX(3, "MusicBrainz Album Id", ["album-id"]))
    tags.add(TXXX(3, "ARTISTS", ["Band", "Guest"]))
    tags.add(TXXX(3, "version", ["Mono"]))
    tags.save(source)
    target = _tagged(tmp_path / "b.m4a")

    identity = read_identity(str(source))
    write_identity(str(target), identity)

    assert identity["albumversion"] == ["Mono"]
    assert identity["artists"] == ["Band", "Guest"]
    assert read_identity(str(target)) == identity


async def _unchanged(factory: Factory, album: Path, old: Path, before: bytes) -> None:
    assert [p.name for p in album.iterdir()] == [old.name]
    assert old.read_bytes() == before
    [row] = await _rows(factory)
    assert (row.file_path, row.codec) == (str(old), "mp3")


@pytest.mark.parametrize(
    "step", ["read_identity", "write_identity", "sync_to_disk", "format_fields"]
)
async def test_a_failure_leaves_the_old_file(
    factory: Factory,
    tmp_path: Path,
    album: Path,
    monkeypatch: pytest.MonkeyPatch,
    step: str,
) -> None:
    old = _tagged(album / "02 - Song.mp3")
    before = old.read_bytes()
    new = _better(tmp_path / "aside")
    await _row(factory, old)

    def broken(*_args: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(file_replacer, step, broken)
    with pytest.raises((ReplacementError, OSError)):
        await replace_track_file(factory, old, new, tmp_path / "music")
    await _unchanged(factory, album, old, before)


async def test_what_cannot_be_replaced(
    factory: Factory, tmp_path: Path, album: Path
) -> None:
    old = _tagged(album / "02 - Song.mp3")
    before = old.read_bytes()
    new = _better(tmp_path / "aside")
    music = tmp_path / "music"
    with pytest.raises(ReplacementError, match="no track"):
        await replace_track_file(factory, old, new, music)
    await _row(factory, old)
    with pytest.raises(ReplacementError, match="cannot carry"):
        await replace_track_file(factory, old, make_audio(tmp_path / "x.ogg"), music)
    with pytest.raises(ReplacementError, match="not in the library"):
        await replace_track_file(factory, old, new, tmp_path / "other")
    await _unchanged(factory, album, old, before)
    # a file the user put there is not overwritten
    taken = make_audio(album / "02 - Song.flac")
    content = taken.read_bytes()
    with pytest.raises(ReplacementError, match="there already"):
        await replace_track_file(factory, old, new, music)
    assert taken.read_bytes() == content
    old.unlink()
    with pytest.raises(ReplacementError):
        await replace_track_file(factory, old, new, music)


async def test_a_stop_before_the_old_file_went_is_finished_later(
    factory: Factory, tmp_path: Path, album: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = _tagged(album / "02 - Song.mp3")
    await _row(factory, old)
    music = tmp_path / "music"

    monkeypatch.setattr(file_replacer, "_unlink", lambda _path: False)
    await replace_track_file(factory, old, _better(tmp_path / "aside"), music)
    assert old.exists()
    monkeypatch.undo()

    await remove_replaced_files(factory, music)

    assert [p.name for p in album.iterdir()] == ["02 - Song.flac"]
    # a file that is somebody's track again is not touched
    async with factory() as session:
        await repository.set_server_state(session, "replaced_files", [str(old)])
    _tagged(old)
    await _row(factory, old)
    await remove_replaced_files(factory, music)
    assert old.exists()
