"""Recordings named by their sound."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
from tests.inbox.audio import make

from app.core.musicbrainz_client import MusicBrainzClient, RequestLimiter
from app.inbox.albums import IncomingTrack
from app.inbox.recognition import (
    SoundRecognizer,
    best_recording,
    make_fingerprint,
    read_recording,
)
from app.pipeline.audio_format import AudioFormat

FLAC = AudioFormat("flac", True, 16, 48000, 700)


def _release(
    number: str, title: str, position: int, *, status: str = "Official",
    kind: str = "Album", secondary: tuple[str, ...] = (), date: str = "1968",
    disc: int = 1,
) -> dict[str, Any]:  # fmt: skip
    return {
        "id": number,
        "title": title,
        "status": status,
        "date": date,
        "artist-credit": [{"name": "Band", "joinphrase": ""}],
        "release-group": {"primary-type": kind, "secondary-types": list(secondary)},
        "media": [{"position": disc, "tracks": [{"position": position}]}],
    }


def _recording(title: str, *releases: dict[str, Any]) -> dict[str, Any]:
    credit = [
        {"name": "Band", "joinphrase": " feat. "}, {"name": "Guest", "joinphrase": ""},
    ]  # fmt: skip
    return {"title": title, "artist-credit": credit, "isrcs": ["X1"],
            "releases": list(releases)}  # fmt: skip


class _World:
    """AcoustID, which names a recording by the length, and MusicBrainz."""

    def __init__(self, recordings: dict[int, dict[str, Any]]) -> None:
        self.recordings = recordings
        self.forms: list[dict[str, list[str]]] = []
        self.refusal: dict[str, Any] | None = None

    def answer(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != "api.acoustid.org":
            number = int(request.url.path.rsplit("/", 1)[-1])
            return httpx.Response(200, json=self.recordings[number])
        assert not request.url.query
        form = parse_qs(request.content.decode())
        self.forms.append(form)
        if self.refusal:
            return httpx.Response(400, json=self.refusal)
        number = int(form["duration"][0])
        found = [{"id": str(number), "sources": 3}, {"id": "999", "sources": 1}]
        results = (
            [{"score": 0.95, "recordings": found}] if number in self.recordings else []
        )
        return httpx.Response(200, json={"status": "ok", "results": results})

    def recognizer(self, key: str = "app", user: str = "") -> SoundRecognizer:
        client = httpx.AsyncClient(transport=httpx.MockTransport(self.answer))
        fast = RequestLimiter(0)
        return SoundRecognizer(
            client, MusicBrainzClient(client, limiter=fast), key, user, limiter=fast
        )


def _track(folder: Path, number: int, **known: Any) -> IncomingTrack:
    path = make(folder / f"{number}.flac", tone=100 + number, seconds=3)
    return IncomingTrack(path, FLAC, duration=number, **known)


async def test_the_release_with_most_of_the_files(tmp_path: Path) -> None:
    hits = _release("hits", "Hits", 9, secondary=("Compilation",), date="1960")
    world = _World(
        {
            1: _recording("One", hits, _release("lp", "The Album", 1)),
            2: _recording("Two", _release("lp", "The Album", 2)),
        }
    )
    tracks = [_track(tmp_path, n) for n in (1, 2, 3)]

    one, two, three = await world.recognizer(user="me").identify(tracks)

    assert (one.title, one.artist, one.album_artist) == (
        "One", "Band feat. Guest", "Band",
    )  # fmt: skip
    assert [(t.album, t.track_number) for t in (one, two)] == [
        ("The Album", 1), ("The Album", 2),
    ]  # fmt: skip
    assert three == tracks[2]
    assert world.forms[0]["client"] == ["app"]
    assert world.forms[0]["user"] == ["me"]


async def test_an_official_plain_album_and_the_earliest(tmp_path: Path) -> None:
    world = _World(
        {
            1: _recording(
                "One",
                _release("a", "Bootleg", 1, status="Bootleg", date="1950"),
                _release("b", "Live", 1, secondary=("Live",), date="1951"),
                _release("c", "Single", 1, kind="Single", date="1952"),
                _release("d", "Reissue", 1, date="1999"),
                _release("e", "Album", 4, date="1968", disc=2),
            )
        }
    )
    [track] = await world.recognizer().identify([_track(tmp_path, 1)])
    assert (track.album, track.track_number, track.disc_number) == ("Album", 4, 2)


async def test_what_is_known_stays(tmp_path: Path) -> None:
    world = _World({1: _recording("One", _release("a", "Album", 4))})
    [track] = await world.recognizer().identify(
        [_track(tmp_path, 1, title="Mine", album="My Mix", track_number=7)]
    )
    assert (track.title, track.album, track.track_number) == ("Mine", "My Mix", 7)
    assert track.artist == "Band feat. Guest"


async def test_an_answer_is_remembered(tmp_path: Path) -> None:
    world = _World({1: _recording("One")})
    recognizer, tracks = world.recognizer(), [_track(tmp_path, 1), _track(tmp_path, 2)]
    first = await recognizer.identify(tracks)
    assert await recognizer.identify(tracks) == first
    assert len(world.forms) == 2


async def test_a_refusal_ends_the_folder(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    world = _World({n: _recording("x") for n in range(1, 9)})
    world.refusal = {"status": "error", "error": {"code": 4, "message": "bad key"}}
    recognizer = world.recognizer("secret-key")
    tracks = [_track(tmp_path, n) for n in range(1, 9)]
    assert await recognizer.identify(tracks) == tracks
    assert recognizer.problem == "AcoustID refused: bad key"
    assert len(world.forms) <= 4
    assert "secret-key" not in caplog.text
    world.refusal = None
    assert (await recognizer.identify(tracks))[0].title == "x"
    assert recognizer.problem is None


async def test_without_a_key_nothing_is_asked(tmp_path: Path) -> None:
    world = _World({})
    recognizer, track = world.recognizer(""), _track(tmp_path, 1)
    assert not recognizer.enabled
    assert await recognizer.identify([track]) == [track]
    assert world.forms == []


async def test_a_fingerprint(tmp_path: Path) -> None:
    sound = make(tmp_path / "a.flac", seconds=10)
    text = await make_fingerprint(sound)
    assert text is not None and text.startswith("AQA")
    (tmp_path / "b.flac").write_bytes(b"junk")
    assert await make_fingerprint(tmp_path / "b.flac") is None


def test_doubtful_answers() -> None:
    assert best_recording({}) is None
    low = {"score": 0.5, "recordings": [{"id": "1"}]}
    assert best_recording({"results": [low, {"score": 1.0}]}) is None
    assert read_recording({}) is None
    assert read_recording({"title": "x"}) is None
