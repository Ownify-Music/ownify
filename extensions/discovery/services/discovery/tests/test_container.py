"""The container as the backend sees it."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest
from tests.conftest import Act, World, contract, problems, recording

from app.config import Settings
from app.main import create_app
from app.texts import catalog

pytestmark = pytest.mark.asyncio

LOCALES = set(catalog()["title"])
PLAYED = [
    {"artist": "Can", "title": f"Song {n}", "album": None, "plays": 3, "played": "x"}
    for n in range(6)
]
NAMES = [f"Band {n} — Tune {n}" for n in range(1, 13)]


def proposed(*names: str) -> str:
    return json.dumps(
        [
            {"artist": a, "title": t, "reason": f"Because of {t}"}
            for a, t in (name.split(" — ") for name in names)
        ]
    )


def names_of(end: dict[str, Any]) -> list[str]:
    return [f"{p['artist']} — {p['title']}" for p in end["result"]["data"]["picks"]]


async def test_the_manifest_keeps_the_protocol(container: httpx.AsyncClient) -> None:
    document = contract()
    if document is None:
        pytest.skip("the protocol is not mounted")
    manifest = (await container.get("/manifest")).json()

    assert problems("Manifest", manifest) == []
    limits = document["limits"]
    labels = [manifest["title"], *(a["label"] for a in manifest["actions"])]
    labels += [o["label"] for f in manifest["settings"] for o in f.get("options", [])]
    for label in labels:
        assert max(map(len, label.values())) <= limits["button_length"], label
    for field in manifest["settings"]:
        assert max(map(len, field["label"].values())) <= limits["label_length"]
    assert {a.get("icon") for a in manifest["actions"]} <= set(document["icons"])


async def test_every_text_is_there_in_every_language() -> None:
    assert len(LOCALES) == 17
    for text_id, versions in catalog().items():
        assert set(versions) == LOCALES, text_id
        assert all(text.strip() for text in versions.values()), text_id
        # a note of a job
        if text_id in ("thinking", "checking"):
            assert max(map(len, versions.values())) <= 200


async def test_only_the_backend_is_answered(world: World) -> None:
    for token, sent in (("right", "wrong"), ("right", None), ("", ""), ("", None)):
        app = create_app(
            Settings(token=token),
            httpx.AsyncClient(transport=httpx.MockTransport(world.answer)),
        )
        headers = {} if sent is None else {"X-Extension-Token": sent}
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://x"
            ) as client,
        ):
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/manifest", headers=headers)).status_code == 401
            for action in ("pick", "preview"):
                answer = await client.post(
                    f"/actions/{action}", json={"job_id": "1"}, headers=headers
                )
                assert answer.status_code == 401


async def test_a_selection_from_what_was_played(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]
    world.owned = {NAMES[0]}

    end = await act("pick", locale="ru")

    # the second to the sixth: the first is owned, and five are wanted
    assert names_of(end) == NAMES[1:6]
    pick = end["result"]["data"]["picks"][0]
    assert pick["reason"] == "Because of Tune 2"
    assert (pick["source"], pick["source_id"]) == ("deezer", "101")
    assert "message" not in end["result"]
    system, user = world.asked[0]["system"], json.loads(world.asked[0]["user"])
    assert "Exactly 12 items" in system and "in Russian" in system
    # no more than three by one artist
    assert user["tracks"] == [f"Can — Song {n}" for n in range(3)]
    notes = [report.get("note") for report in world.reports[:-1]]
    assert notes == ["Подбираю подходящее…", "Проверяю треки…"]


async def test_a_quiet_week_looks_at_the_month(world: World, act: Act) -> None:
    world.played = {7: PLAYED[:2], 30: PLAYED}
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]

    await act("pick")

    assert len(json.loads(world.asked[0]["user"])["tracks"]) == 3


async def test_nothing_was_played(world: World, act: Act) -> None:
    end = await act("pick")

    assert end["error"]["message"].startswith("Nothing has been played")
    assert world.asked == []


async def test_settings_choose_the_number_and_the_distance(
    world: World, act: Act
) -> None:
    world.played = {7: PLAYED}
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]

    end = await act("pick", settings={"picks": 3, "distance": "far"})

    assert len(names_of(end)) == 3
    assert "Exactly 8 items" in world.asked[0]["system"]
    assert "Go far" in world.asked[0]["system"]


async def test_invented_tracks_are_replaced_in_a_second_round(
    world: World, act: Act
) -> None:
    world.played = {7: PLAYED}
    world.know(*NAMES[:6])
    world.answers = [
        proposed("Nobody — Nothing", "No One — Nil", *NAMES[:2]),
        proposed(NAMES[0], *NAMES[2:6]),
    ]

    end = await act("pick")

    assert names_of(end) == NAMES[:5]
    refused = json.loads(world.asked[1]["user"])["do_not_repeat"]
    assert "Nobody — Nothing" in refused and NAMES[0] in refused
    # iTunes was asked about what Deezer does not have, once each
    assert world.searched.count(("itunes", "Nobody Nothing")) == 1


async def test_fewer_than_wanted_are_shown(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.know(NAMES[0])
    world.answers = [proposed(NAMES[0]), 502]

    assert names_of(await act("pick")) == NAMES[:1]


async def test_nothing_exists(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.answers = [proposed("Nobody — Nothing"), proposed("No One — Nil")]

    end = await act("pick")

    assert end["error"]["message"].startswith("Nothing new was found")


async def test_an_unreadable_answer_is_asked_for_again(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.know(*NAMES)
    world.answers = ["I would rather talk.", proposed(*NAMES)]

    end = await act("pick")

    assert len(names_of(end)) == 5
    assert "could not be read" in world.asked[1]["system"]


async def test_a_model_that_never_answers_in_json(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.answers = ["No.", "Still no."]

    end = await act("pick")

    assert end["error"]["message"].startswith("The language model gave no usable")
    assert len(world.asked) == 2


@pytest.mark.parametrize(
    ("status", "text"), [(503, "no key"), (429, "used up"), (502, "no usable")]
)
async def test_the_model_is_not_there(
    world: World, act: Act, status: int, text: str
) -> None:
    world.played = {7: PLAYED}
    world.answers = [status]

    assert text in (await act("pick"))["error"]["message"]


async def test_deezer_is_down(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.deezer_down = True
    world.itunes = {"Radiohead Airbag": recording("itunes_search_airbag")}
    world.answers = [proposed("Radiohead — Airbag"), proposed("Nobody — Nothing")]

    end = await act("pick")

    assert end["result"]["data"]["picks"][0]["source"] == "itunes"
    assert end["result"]["data"]["picks"][0]["year"] == 1997


async def test_both_catalogs_are_down(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.deezer_down = world.itunes_down = True
    world.answers = [proposed(*NAMES)]

    end = await act("pick")

    assert end["error"]["message"].startswith("The music catalogs do not answer")
    assert len(world.asked) == 1


async def test_the_library_is_down(world: World, act: Act) -> None:
    world.played = {7: PLAYED}
    world.know(*NAMES)
    world.library_down = True
    world.answers = [proposed(*NAMES)]

    assert "library" in (await act("pick"))["error"]["message"]


async def test_no_artist_more_than_twice(world: World, act: Act) -> None:
    same = [f"Neu — Track {n}" for n in range(4)]
    world.played = {7: PLAYED}
    world.know(*same, *NAMES[:3])
    world.answers = [proposed(*same, *NAMES[:3])]

    assert names_of(await act("pick")) == [*same[:2], *NAMES[:3]]


async def test_earlier_picks_are_not_repeated(world: World, act: Act) -> None:
    shown = [{"artist": "Band 1", "title": "Tune 1"}]
    world.previous = [{"message": None, "data": {"picks": shown}, "open": None}]
    world.played = {7: PLAYED}
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]

    assert names_of(await act("pick")) == NAMES[1:6]
    assert NAMES[0] in json.loads(world.asked[0]["user"])["do_not_repeat"]


async def test_similar_to_an_album(world: World, act: Act) -> None:
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]
    target = {
        "kind": "album",
        "id": "al-1",
        "artist": "Can",
        "album": "Ege Bamyası",
        "tracks": [{"title": "Vitamin C"}, {"title": "Spoon", "artist": "Can"}],
    }

    result = (await act("similar", target=target))["result"]

    assert result["data"]["about"] == "Can — Ege Bamyası"
    assert result["open"] == {"path": "/radar?job=job-1"}
    assert result["message"].startswith("Band 1 — Tune 1\nBecause of Tune 1\n\nBand 2")
    asked = json.loads(world.asked[0]["user"])["tracks"]
    assert asked == ["Can — Vitamin C", "Can — Spoon"]


@pytest.mark.parametrize("kind", ["request", "track"])
async def test_one_track_is_started_from_itself(
    world: World, act: Act, kind: str
) -> None:
    world.know(*NAMES)
    world.answers = [proposed(*NAMES)]
    target = {
        "kind": kind,
        "id": "r-1",
        "artist": "Can",
        "title": "Spoon",
        "album": "Ege Bamyası",
        "tracks": [{"title": "Vitamin C"}, {"title": "Spoon"}],
    }

    end = await act("similar", target=target)

    assert end["result"]["data"]["about"] == "Can — Spoon"
    assert json.loads(world.asked[0]["user"])["tracks"] == ["Can — Spoon"]


async def test_an_album_or_named_tracks_as_the_start(world: World, act: Act) -> None:
    world.know(*NAMES)
    world.album = {
        "artist": "Can",
        "name": "Future Days",
        "tracks": [{"title": "Moonshake"}],
    }
    world.answers = [proposed(*NAMES), proposed(*NAMES)]

    end = await act("pick", params={"basis": "album", "album_id": "al/../1"})
    assert end["result"]["data"]["about"] == "Can — Future Days"

    world.reports.clear()
    tracks = [{"artist": "Neu!", "title": "Hallogallo"}, {"artist": "", "title": "x"}]
    end = await act("pick", params={"basis": "tracks", "tracks": tracks})
    assert end["result"]["data"]["about"] == "Neu! — Hallogallo"


async def test_a_call_that_makes_no_sense_is_refused(
    container: httpx.AsyncClient, world: World
) -> None:
    for action, call in (
        ("pick", {"params": {"basis": "album"}}),
        ("pick", {"params": {"basis": "tracks", "tracks": ["x", {"artist": "A"}]}}),
        ("pick", {"params": {"basis": "moon"}}),
        ("similar", {}),
        ("dance", {}),
    ):
        answer = await container.post(
            f"/actions/{action}", json={"job_id": "1", **call}
        )
        assert answer.status_code == 400
        assert problems("Refusal", answer.json()) == []
    assert world.reports == []


async def test_a_job_nobody_waits_for_stops(
    container: httpx.AsyncClient, world: World
) -> None:
    world.played = {7: PLAYED}
    world.report_status = 409

    await container.post("/actions/pick", json={"job_id": "1"})
    for _ in range(50):
        if world.reports:
            break
        await _tick()
    await _tick()

    assert len(world.reports) == 1 and world.asked == []


async def _tick() -> None:
    await asyncio.sleep(0.01)


async def test_a_preview_is_answered_at_once(
    container: httpx.AsyncClient, world: World
) -> None:
    world.deezer = {"/track/138539971": recording("deezer_track")}

    async def ask(track_id: str) -> httpx.Response:
        params = {"source": "deezer", "id": track_id}
        return await container.post(
            "/actions/preview", json={"job_id": "1", "params": params}
        )

    there, missing = await ask("138539971"), await ask("5")
    world.deezer_down = True
    down = await ask("138539971")

    assert problems("ActionAnswer", there.json()) == []
    assert "dzcdn.net" in there.json()["result"]["data"]["url"]
    assert missing.json() == {"result": {"data": None}}
    assert down.status_code == 409
