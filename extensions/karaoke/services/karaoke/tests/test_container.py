"""The container as the backend sees it."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import httpx
import numpy as np
import pytest
from tests.conftest import Act, World, contract, problems, samples, song, target

from app import jobs
from app.config import Settings
from app.main import create_app
from app.texts import catalog

LOCALES = set(catalog()["title"])


async def test_the_manifest_keeps_the_protocol(container: httpx.AsyncClient) -> None:
    document = contract()
    if document is None:
        pytest.skip("the protocol is not mounted")
    manifest = (await container.get("/manifest")).json()

    assert problems("Manifest", manifest) == []
    limit = document["limits"]["button_length"]
    for label in [manifest["title"], *(a["label"] for a in manifest["actions"])]:
        assert max(map(len, label.values())) <= limit, label
    assert {a["icon"] for a in manifest["actions"]} <= set(document["icons"])


def test_every_text_is_there_in_every_language() -> None:
    assert len(LOCALES) == 17
    for text_id, versions in catalog().items():
        assert set(versions) == LOCALES, text_id
        holes = {part.split("}")[0] for part in versions["en"].split("{")[1:]}
        for text in versions.values():
            assert text.strip(), text_id
            assert {p.split("}")[0] for p in text.split("{")[1:]} == holes, text


async def test_only_the_backend_is_answered(world: World) -> None:
    for token, sent in (("right", "wrong"), ("right", None), ("", ""), ("", None)):
        app = create_app(Settings(token=token, models_dir=world.models))
        headers = {} if sent is None else {"X-Extension-Token": sent}
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://x"
            ) as client,
        ):
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/manifest", headers=headers)).status_code == 401
            answer = await client.post(
                "/actions/words", json={"job_id": "1"}, headers=headers
            )
            assert answer.status_code == 401


async def test_the_song_without_its_voice(
    world: World, act: Act, tmp_path: Path
) -> None:
    whole = song(tmp_path / "a.flac", 20, "-sample_fmt", "s32")
    world.files["Band/One/a.flac"] = whole.read_bytes()

    end = await act("instrumental", "Band/One/a.flac", locale="ru")

    assert end["result"]["message"].startswith("Версия без голоса")
    made = tmp_path / "made.flac"
    made.write_bytes(world.instrumentals["Band/One/a.flac"])
    before, after = samples(whole), samples(made)
    assert before.shape == after.shape
    # across the seams of the pieces, too
    assert np.abs(after[0] - before[0]).max() < 1e-4
    assert np.abs(after[1]).max() < 1e-4
    bits = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=bits_per_raw_sample",
         "-of", "csv=p=0", str(made)],
        capture_output=True, check=True, text=True,
    ).stdout  # fmt: skip
    assert bits.strip().strip(",") == "24"
    shares = [report["progress"] for report in world.reports[:-1]]
    assert shares == sorted(shares) and shares[-1] <= 99


async def test_the_times_of_the_words(world: World, act: Act, tmp_path: Path) -> None:
    path = "Band/One/a.flac"
    world.files[path] = song(tmp_path / "a.flac", 30).read_bytes()
    world.lyrics[path] = [
        {"time_ms": None, "text": "[Chorus]"},
        {"time_ms": 1000, "text": "Go on"},
        {"time_ms": 25_000, "text": "Stop"},
    ]
    world.model.sung = [
        ("g", 1.2), ("o", 1.4), ("o", 2.0), ("n", 2.2),
        ("s", 25.1), ("t", 25.2), ("o", 25.3), ("p", 25.4),
    ]  # fmt: skip

    end = await act("words", path)

    assert "light up" in end["result"]["message"]
    words = world.words[path]
    assert words["duration_ms"] == 30_000
    assert words["lines"] == [
        {
            "time_ms": 1000,
            "words": [
                {"start_ms": 1200, "end_ms": 1420, "text": "Go "},
                {"start_ms": 2000, "end_ms": 2620, "text": "on"},
            ],
        },
        {
            "time_ms": 25_000,
            "words": [{"start_ms": 25_100, "end_ms": 25_820, "text": "Stop"}],
        },
    ]


async def test_an_album_says_what_is_missing(
    world: World, act: Act, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = song(tmp_path / "a.flac", 5).read_bytes()
    world.files = {"good": data, "other": data, "broken": b"nothing"}
    world.lyrics = {
        name: [{"time_ms": None, "text": "go"}] for name in ("good", "broken")
    }
    world.lyrics["other"] = [{"time_ms": None, "text": "жжж"}]
    world.model.sung = [("g", 1.0), ("o", 1.5)]

    end = await act("words", "good", "other", "broken", "silent")

    assert end["result"]["data"] == {"made": 1, "tracks": 4}
    message = end["result"]["message"]
    assert "Tracks: 1 of 4" in message
    for reason, title in (
        ("do not match what is sung", "other"),
        ("could not be read", "broken"),
        ("no lyrics to sing", "silent"),
    ):
        assert f"• {title}" in message.split(reason)[1].split("\n\n")[0]

    # one track, or all of them: a failure
    end = await act("words", "silent")
    assert end == {"error": {"message": "There are no lyrics to sing."}}
    end = await act("words", "silent", "other")
    assert "Tracks: 0 of 2" in end["error"]["message"]
    monkeypatch.setattr(jobs, "LONGEST_SECONDS", 3)
    end = await act("instrumental", "good")
    assert end["error"]["message"].startswith("Longer than")


@pytest.mark.parametrize(
    ("call", "status", "said"),
    [
        ("/files/instrumental", 422, "changed meanwhile"),
        ("/files/instrumental", 500, "could not be read"),
        ("/files", 502, "could not be read"),
    ],
)
async def test_a_backend_that_refuses(
    world: World, act: Act, tmp_path: Path, call: str, status: int, said: str
) -> None:
    world.files["a"] = song(tmp_path / "a.flac", 2).read_bytes()
    world.refuse[call] = status
    end = await act("instrumental", "a")
    assert said in end["error"]["message"]


async def test_one_after_another_until_nobody_waits(
    world: World, container: httpx.AsyncClient, tmp_path: Path
) -> None:
    world.files["a"] = song(tmp_path / "a.flac", 60).read_bytes()
    for number in (1, 2):
        body = {"job_id": f"job-{number}", "locale": "en", "target": target("a")}
        answer = await container.post("/actions/instrumental", json=body)
        assert answer.status_code == 202
    for _ in range(2000):
        if len(world.ends) == 2:
            break
        await asyncio.sleep(0.01)
    assert len(world.ends) == 2
    assert any("before this one" in str(r.get("note")) for r in world.reports)

    # the backend gave the job up: no end is reported, and the next one has its turn
    world.report_status = 409
    world.reports.clear()
    body = {"job_id": "job-3", "locale": "en", "target": target(*["a"] * 50)}
    await container.post("/actions/instrumental", json=body)
    runner = container._transport.app.state.jobs  # type: ignore[attr-defined]
    for _ in range(1000):
        if not runner._running:
            break
        await asyncio.sleep(0.01)
    assert not runner._running and not runner._turn.locked()
    assert world.ends == []


async def test_what_makes_no_sense(container: httpx.AsyncClient) -> None:
    body = {"job_id": "1", "target": {"kind": "album", "id": "a", "tracks": [{}]}}
    refused = await container.post("/actions/words", json=body)
    assert refused.status_code == 409
    assert "does not know the files" in refused.json()["message"]
    assert (await container.post("/actions/dance", json=body)).status_code == 400
