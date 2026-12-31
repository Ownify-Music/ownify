"""Word lyrics and instrumentals: what containers bring and people use."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any, NamedTuple

import httpx
import pytest
from mutagen.flac import FLAC, Picture
from mutagen.mp3 import MP3
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.remote.remote_fake import (
    TOKEN,
    exchange_problems,
    manifest,
    mounted,
)
from tests.remote.world import World
from tests.trim.sounds import make, samples

from app.audio.replaygain import _MP4_FREEFORM, copy_gain
from app.db.models import Request, Track
from app.lyrics.lyrics_files import as_text
from app.lyrics.lyrics_provider import LyricsResult
from app.lyrics.word_files import read_words
from app.singalong.instrumental import InstrumentalError, hidden_beside
from app.singalong.service import MAX_FILE_BYTES, Singalong

OWNER, OTHER, ADMIN = 1, 2, 9
LRC = "[00:01.00] All night / Всю ночь\n[00:03.00] Long gone / Давно ушла\n"
WORDS = [
    {
        "time_ms": 1000,
        "words": [
            {"start_ms": 1000, "end_ms": 1500, "text": "All "},
            {"start_ms": 1500, "end_ms": 2000, "text": "night"},
        ],
    },
    {
        "time_ms": 3000,
        "words": [
            {"start_ms": 3000, "end_ms": 3500, "text": "Long "},
            {"start_ms": 3500, "end_ms": 4000, "text": "gone"},
        ],
    },
]


class _Lyrics:
    """Finds the original again."""

    def __init__(self) -> None:
        self.found: LyricsResult | None = None

    async def original_of(self, _track_id: int) -> LyricsResult | None:
        return self.found


class _Rescan:
    def __init__(self) -> None:
        self.asked: list[str] = []

    async def soon(self) -> None:
        self.asked.append("soon")

    async def now(self) -> bool:
        self.asked.append("now")
        return True


class Env(NamedTuple):
    music: Path
    factory: async_sessionmaker[AsyncSession]
    singalong: Singalong
    lyrics: _Lyrics
    rescan: _Rescan
    client: httpx.AsyncClient
    song: Path

    async def call(self, method: str, path: str, **body: Any) -> httpx.Response:
        """A call of the container, checked against the contract."""
        answer = await self.client.request(
            method, f"/api/v1/extension{path}", headers={"X-Extension-Token": TOKEN},
            **body,
        )  # fmt: skip
        if mounted() and "json" in answer.headers.get("content-type", "json"):
            found = answer.json() if answer.content else None
            plain = f"/api/v1/extension{path.split('?')[0]}"
            assert not exchange_problems(
                "container", method, plain, body.get("json"), answer.status_code, found
            )
        return answer

    async def row(self, user: int = OWNER, **values: Any) -> Track:
        async with self.factory() as session:
            row = Track(**{
                "title": "Song", "file_path": str(self.song), "duration": 8,
                "lyrics_status": "translated", "source_language": "en",
                "lyrics_file_path": str(self.song.with_suffix(".lrc")), **values,
            })  # fmt: skip
            session.add(
                Request(
                    telegram_user_id=user,
                    source_type="link",
                    status="completed",
                    tracks=[row],
                )
            )
            await session.commit()
            return row


@pytest.fixture
async def env(tmp_path: Path) -> AsyncIterator[Env]:
    world = await World.create(tmp_path)
    world.fake.manifest = manifest(needs=["lyrics", "files"])
    await world.restart()
    music = tmp_path / "music"
    song = make(music / "Band" / "One" / "01 - Song.flac", sound=8)
    song.with_suffix(".lrc").write_text(LRC, "utf-8", newline="\n")
    lyrics, rescan = _Lyrics(), _Rescan()
    app = world.app()
    app.state.singalong = Singalong(
        world.factory,
        music,
        lyrics,  # type: ignore[arg-type]
        rescan,  # type: ignore[arg-type]
        is_admin=lambda user: user == ADMIN,
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield Env(
            music, world.factory, app.state.singalong, lyrics, rescan, client, song
        )
    await world.engine.dispose()


PATH = "Band/One/01%20-%20Song.flac"


# ─── Lyrics ───────────────────────────────────────────────────────────────────


async def test_the_original_is_what_is_sung(env: Env) -> None:
    await env.row()
    answer = await env.call("GET", f"/lyrics?path={PATH}")
    assert answer.json() == {
        "language": "en",
        "lines": [
            {"time_ms": 1000, "text": "All night"},
            {"time_ms": 3000, "text": "Long gone"},
        ],
    }
    # signs with a reading: only the signs
    env.song.with_suffix(".lrc").write_text("[00:01.00] 愛 (ai) / любовь\n", "utf-8")
    answer = await env.call("GET", f"/lyrics?path={PATH}")
    assert [line["text"] for line in answer.json()["lines"]] == ["愛"]


async def test_a_file_with_a_translation_only(env: Env) -> None:
    await env.row()
    env.song.with_suffix(".lrc").write_text(
        "[00:01.00] Всю ночь\n[00:03.00] Давно ушла\n", "utf-8"
    )
    assert (await env.call("GET", f"/lyrics?path={PATH}")).status_code == 404

    env.lyrics.found = LyricsResult(
        kind="synced", text="[00:01.00] All night\n[00:03.00] Long gone", provider="x"
    )
    answer = await env.call("GET", f"/lyrics?path={PATH}")
    assert answer.json()["lines"][1] == {"time_ms": 3000, "text": "Long gone"}

    body = {"path": "Band/One/01 - Song.flac", "duration_ms": 8000, "lines": WORDS}
    assert (await env.call("PUT", "/lyrics/words", json=body)).status_code == 204
    [first, _] = read_words(env.song) or []
    assert (first.text, first.translation) == ("All night", "Всю ночь")
    assert first.words[1].start_ms == 1500
    # one file, known to the database and shown to the player
    beside = {path.suffix for path in env.song.parent.iterdir()}
    assert beside == {".flac", ".ttml"}
    async with env.factory() as session:
        row = await session.get(Track, 1)
    assert row is not None
    assert row.lyrics_file_path == str(env.song.with_suffix(".ttml"))
    assert env.rescan.asked == ["soon"]
    # again: the same file
    assert (await env.call("PUT", "/lyrics/words", json=body)).status_code == 204
    assert env.rescan.asked == ["soon"]


async def test_plain_lyrics(env: Env) -> None:
    env.song.with_suffix(".lrc").unlink()
    plain = env.song.with_suffix(".txt")
    plain.write_text("All night\n\nLong gone\n", "utf-8")
    await env.row(lyrics_file_path=str(plain), lyrics_status="untranslated")
    answer = await env.call("GET", f"/lyrics?path={PATH}")
    assert answer.json()["lines"] == [
        {"time_ms": None, "text": "All night"},
        {"time_ms": None, "text": "Long gone"},
    ]


async def test_words_that_do_not_fit(env: Env) -> None:
    await env.row()
    body = {"path": "Band/One/01 - Song.flac", "duration_ms": 8000, "lines": WORDS}
    # the file was trimmed meanwhile
    refused = await env.call(
        "PUT", "/lyrics/words", json={**body, "duration_ms": 12_000}
    )
    assert (refused.status_code, refused.json()["code"]) == (409, "lyrics_changed")
    # the lyrics are others by now
    env.song.with_suffix(".lrc").write_text("[00:02.00] Else\n", "utf-8")
    assert (await env.call("PUT", "/lyrics/words", json=body)).status_code == 409
    assert not env.song.with_suffix(".ttml").exists()


# ─── Files ────────────────────────────────────────────────────────────────────


def _tag(song: Path) -> None:
    audio = FLAC(song)
    audio.update({
        "title": "Song", "artist": "Band", "album": "One", "tracknumber": "1",
        "discnumber": "1", "isrc": "RU0000000001", "musicbrainz_trackid": "m1",
        "musicbrainz_albumid": "a1", "lyrics": "words",
        "replaygain_track_gain": "-3.00 dB", "replaygain_track_peak": "0.900000",
    })  # fmt: skip
    cover = Picture()
    cover.data, cover.mime, cover.type = b"\xff\xd8\xffcover", "image/jpeg", 3
    audio.add_picture(cover)
    audio.save()


async def test_an_instrumental_comes_and_goes(env: Env) -> None:
    await env.row()
    _tag(env.song)
    os.chmod(env.song, 0o644)
    assert (await env.call("GET", f"/files?path={PATH}")).content == (
        env.song.read_bytes()
    )
    quiet = make(env.music.parent / "quiet.flac", before=8, sound=0)
    sent = samples(quiet)
    answer = await env.call(
        "PUT", f"/files/instrumental?path={PATH}", content=quiet.read_bytes()
    )
    assert answer.status_code == 204, answer.text
    copy = env.song.with_name("01 - Song [Instrumental].flac")
    audio = FLAC(copy)
    assert samples(copy) == sent
    assert {name: values[0] for name, values in audio.tags.as_dict().items()} == {
        "title": "Song (Instrumental)", "artist": "Band", "album": "One",
        "tracknumber": "1", "discnumber": "99", "discsubtitle": "Instrumental",
        "musicbrainz_albumid": "a1",
        "replaygain_track_gain": "-3.00 dB", "replaygain_track_peak": "0.900000",
    }  # fmt: skip
    assert audio.pictures[0].data == b"\xff\xd8\xffcover"
    assert copy.with_suffix(".lrc").read_text("utf-8") == LRC
    assert copy.stat().st_mode & 0o777 == 0o644
    assert not [path for path in copy.parent.iterdir() if path.name.startswith(".")]
    assert env.rescan.asked == ["soon"]

    row = await env.row()
    offer = await env.singalong.offer(row, OWNER)
    assert offer == (False, True, True)
    # a copy is not a track to make another copy of
    assert await env.singalong.track("Band/One/01 - Song [Instrumental].flac") is None
    await env.singalong.remove(row, "instrumental", OWNER)
    assert sorted(path.name for path in copy.parent.iterdir()) == [
        "01 - Song.flac",
        "01 - Song.lrc",
    ]
    assert env.rescan.asked[-1] == "now"
    assert await env.singalong.offer(row, OWNER) is None


@pytest.mark.parametrize("sent", ["short", "mp3", "nonsense"])
async def test_what_is_no_instrumental(env: Env, sent: str) -> None:
    await env.row()
    outside = env.music.parent
    data = {
        "short": lambda: make(outside / "a.flac", sound=5).read_bytes(),
        "mp3": lambda: make(outside / "a.mp3", sound=8).read_bytes(),
        "nonsense": lambda: b"nothing",
    }[sent]()
    refused = await env.call("PUT", f"/files/instrumental?path={PATH}", content=data)
    assert (refused.status_code, refused.json()["code"]) == (422, "invalid_request")
    assert len(list(env.song.parent.iterdir())) == 2


async def test_a_file_without_an_end(env: Env, monkeypatch: Any) -> None:
    row = await env.row()
    monkeypatch.setattr("app.singalong.service.MAX_FILE_BYTES", 10)
    assert MAX_FILE_BYTES > 10

    async def chunks() -> AsyncIterator[bytes]:
        while True:
            yield b"12345678"

    with pytest.raises(InstrumentalError):
        await env.singalong.take_instrumental(row, chunks())
    assert not hidden_beside(env.song).exists()


@pytest.mark.parametrize(
    "path", ["../other.flac", "Band/One/02.flac", "/etc/passwd", "Band/../../x.flac"]
)
async def test_only_tracks_of_the_library(env: Env, path: str) -> None:
    await env.row()
    (env.music.parent / "other.flac").write_bytes(b"x")
    (env.song.parent / "02.flac").write_bytes(b"x")
    for call in ("/lyrics", "/files"):
        assert (await env.call("GET", f"{call}?path={path}")).status_code == 404


async def test_the_manifest_has_to_ask(env: Env) -> None:
    await env.row()
    directory = env.client._transport.app.state.remote_directory  # type: ignore[attr-defined]
    directory.known("demo").needs.remove("files")
    refused = await env.call("GET", f"/files?path={PATH}")
    assert refused.status_code == 403
    assert (await env.call("GET", f"/lyrics?path={PATH}")).status_code == 200


def test_the_gain_of_every_format(tmp_path: Path) -> None:
    from mutagen.id3 import TXXX
    from mutagen.mp4 import MP4, MP4FreeForm

    target = make(tmp_path / "copy.flac", sound=1)
    mp3 = make(tmp_path / "a.mp3", sound=1)
    audio = MP3(mp3)
    if audio.tags is None:
        audio.add_tags()
    audio.tags.add(TXXX(desc="replaygain_track_gain", text="-1.00 dB"))
    audio.tags.add(TXXX(desc="mood", text="calm"))
    audio.save()
    copy_gain(str(mp3), target)
    assert FLAC(target)["replaygain_track_gain"] == ["-1.00 dB"]
    m4a = make(tmp_path / "a.m4a", sound=1)
    mp4 = MP4(m4a)
    mp4[f"{_MP4_FREEFORM}REPLAYGAIN_TRACK_GAIN"] = [MP4FreeForm(b"-2.00 dB")]
    mp4.save()
    copy_gain(str(m4a), target)
    assert FLAC(target)["replaygain_track_gain"] == ["-2.00 dB"]
    copy_gain(str(tmp_path / "gone.ogg"), target)
    assert "mood" not in FLAC(target)


# ─── The Mini App ─────────────────────────────────────────────────────────────


@pytest.fixture
def pages(env: Env) -> Env:
    app = env.client._transport.app  # type: ignore[attr-defined]

    class _Pages:
        async def find(self, _song: str, _user: int | None = None) -> Any:
            async with env.factory() as session:
                return SimpleNamespace(row=await session.get(Track, 1))

    app.state.track_page_service = _Pages()
    return env


async def test_the_routes(pages: Env) -> None:
    await pages.row()
    base = "/api/v1/tma/tracks/s1"
    assert (await pages.client.get(f"{base}/words")).json() == {"lines": []}
    body = {"path": "Band/One/01 - Song.flac", "duration_ms": 8000, "lines": WORDS}
    await pages.call("PUT", "/lyrics/words", json=body)
    [first, _] = (await pages.client.get(f"{base}/words")).json()["lines"]
    assert first == {
        "time_ms": 1000, "text": "All night", "second": "Всю ночь",
        "words": WORDS[0]["words"],
    }  # fmt: skip
    assert (await pages.client.delete(f"{base}/words")).status_code == 204
    assert (await pages.client.delete(f"{base}/instrumental")).status_code == 204
    assert (await pages.client.delete(f"{base}/lyrics")).status_code in (405, 422)
    assert read_words(pages.song) is None
    text = as_text(pages.song.with_suffix(".ttml").read_text("utf-8"))
    assert text == LRC


async def test_what_others_have_stays(pages: Env) -> None:
    await pages.row()
    row = await pages.row(user=OTHER)
    pages.song.with_name("01 - Song [Instrumental].flac").write_bytes(b"x")
    assert await pages.singalong.offer(row, OWNER) == (False, True, False)
    refused = await pages.client.delete("/api/v1/tma/tracks/s1/instrumental")
    assert (refused.status_code, refused.json()["code"]) == (403, "admin_only")
    assert (await pages.singalong.offer(row, ADMIN)).may_remove  # type: ignore[union-attr]
