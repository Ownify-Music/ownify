"""Starting an action, its reports and its end."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from tests.remote.remote_fake import manifest
from tests.remote.world import USER, World

from app.db.models import ExtensionJob
from app.remote.actions import KEPT_JOBS, TargetRef
from app.remote.errors import ActionError
from app.remote.protocol import JobReport

ALBUM = TargetRef("album", "al-1")
SIMILAR = "/actions/similar"


async def _start(world: World, **changes: Any) -> ExtensionJob:
    given = {"target": ALBUM, "params": {}, "origin": "bot", **changes}
    user = given.pop("user", USER)
    action = given.pop("action", "similar")
    return await world.actions.start(user, "demo", action, **given)


def _report(**fields: Any) -> JobReport:
    return JobReport.model_validate(fields)


async def test_the_container_gets_the_facts_and_never_the_user(world: World) -> None:
    await world.request()

    job = await _start(world, params={"seed": 3})

    (body,) = world.fake.bodies(SIMILAR)
    assert body["job_id"] == job.id and body["locale"] == "ru"
    assert body["settings"] == {"loud": True, "mood": "calm", "count": 5}
    assert body["params"] == {"seed": 3}
    target = body["target"]
    assert (target["artist"], target["album"], target["year"]) == (
        "Kino",
        "Night",
        1986,
    )
    assert [track["title"] for track in target["tracks"]] == ["Song 1", "Song 2"]
    assert target["tracks"][0]["isrc"] == "RU0000000001"
    assert target["tracks"][0]["path"] is None
    assert "telegram" not in str(body)
    assert job.state == "running"


@pytest.mark.parametrize("kind", ["album", "track", "request"])
async def test_paths_are_given_only_to_an_action_that_asks(
    world: World, kind: str
) -> None:
    request_id = await world.request()
    actions = manifest()["actions"]
    actions[0]["files"] = True
    world.fake.manifest = manifest(actions=actions)
    await world.restart()

    ids = {"album": "al-1", "track": "s2", "request": request_id}
    await _start(world, target=TargetRef(kind, ids[kind]))  # type: ignore[arg-type]

    target = world.fake.bodies(SIMILAR)[0]["target"]
    paths = [track["path"] for track in target["tracks"]]
    expected = ["Kino/Night/01.flac", "Kino/Night/02.flac"]
    assert paths == (expected[1:] if kind == "track" else expected)
    if kind == "track":
        assert (target["title"], target["isrc"]) == ("Song 2", "RU0000000002")


async def test_an_answer_at_once_ends_the_job(world: World) -> None:
    result = {"message": "Готово", "data": {"n": 1}, "open": {"path": "/demo?job=1"}}
    world.fake.on(SIMILAR, 200, {"result": result})

    job = await _start(world)

    assert (job.state, job.result) == ("done", result)
    (told,) = world.notifier.sent
    assert told["request_id"] == f"job:{job.id}"
    assert told["payload"] == {
        "extension": "demo",
        "title": "Демо",
        "state": "done",
        "message": "Готово",
        "error_code": None,
        "open_path": "/demo?job=1",
        "reply_to_message_id": None,
    }


async def test_a_refusal_is_told_in_the_containers_words(world: World) -> None:
    world.fake.on(SIMILAR, 409, {"message": "Уже есть"})

    job = await _start(world)

    assert (job.state, job.error_code) == ("failed", "extension_refused")
    assert world.notifier.sent[0]["payload"]["message"] == "Уже есть"


async def test_a_container_that_is_down_fails_the_job(world: World) -> None:
    world.fake.down = True

    job = await _start(world)
    assert (job.state, job.error_code) == ("failed", "extension_unavailable")

    # the failed call and one more unanswered look take it off the list
    await world.directory.refresh_all()
    with pytest.raises(ActionError) as refused:
        await _start(world)
    assert refused.value.code == "extension_unavailable"


@pytest.mark.parametrize(
    "answer", [(500, None), (200, {"result": {"open": {"path": "https://x.org"}}})]
)
async def test_a_broken_answer_fails_the_job(
    world: World, answer: tuple[int, Any]
) -> None:
    world.fake.lenient = True
    world.fake.on(SIMILAR, *answer)

    assert (await _start(world)).state == "failed"


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"action": "nothing"}, "extension_unavailable"),
        ({"target": None}, "invalid_request"),
        ({"action": "page_only"}, "invalid_request"),
        ({"params": {"text": "x" * 9000}}, "invalid_request"),
        ({"target": TargetRef("album", "al-9")}, "library_item_not_found"),
        ({"target": TargetRef("track", "s9")}, "library_item_not_found"),
        ({"target": TargetRef("request", "nope")}, "request_not_found"),
    ],
)
async def test_what_does_not_fit_is_refused_before_the_call(
    world: World, changes: dict[str, Any], code: str
) -> None:
    with pytest.raises(ActionError) as refused:
        await _start(world, **changes)

    assert refused.value.code == code
    assert [path for path, _ in world.fake.calls if path != "/manifest"] == []


async def test_another_users_request_is_no_target(world: World) -> None:
    request_id = await world.request(telegram_user_id=2)

    with pytest.raises(ActionError) as refused:
        await _start(world, target=TargetRef("request", request_id))

    assert refused.value.code == "request_not_found"


async def test_a_library_that_is_down_is_named(world: World) -> None:
    world.navidrome.down = True

    with pytest.raises(ActionError) as refused:
        await _start(world)

    assert refused.value.code == "navidrome_unavailable"


async def test_a_double_tap_is_one_job(world: World) -> None:
    first, second = await asyncio.gather(_start(world), _start(world))

    assert first.id == second.id
    assert len(world.fake.bodies(SIMILAR)) == 1

    others = [
        await _start(world, user=2),
        await _start(world, params={"seed": 1}),
        await _start(world, target=TargetRef("track", "s1")),
    ]
    assert len({first.id, *(job.id for job in others)}) == 4


async def test_reports_move_a_job_until_it_ends(world: World) -> None:
    job = await _start(world, origin="mini_app")
    actions = world.actions

    assert await actions.report("demo", job.id, _report(progress=40, note="Ищу")) == (
        "taken"
    )
    seen = await actions.job(USER, job.id)
    assert seen is not None and (seen.progress, seen.note) == (40, "Ищу")
    # progress without a note keeps the note
    await actions.report("demo", job.id, _report(progress=50))
    seen = await actions.job(USER, job.id)
    assert seen is not None and (seen.progress, seen.note) == (50, "Ищу")

    result = {"data": {"picks": []}}
    assert await actions.report("demo", job.id, _report(result=result)) == "taken"
    for late in ({"progress": 60}, {"error": {"message": "x"}}, {"result": {}}):
        assert await actions.report("demo", job.id, _report(**late)) == "finished"
    seen = await actions.job(USER, job.id)
    assert seen is not None and (seen.state, seen.result) == ("done", result)
    # started on the page: the page shows it, the bot stays silent
    assert world.notifier.sent == []


async def test_an_error_report_keeps_its_words(world: World) -> None:
    job = await _start(world)

    await world.actions.report("demo", job.id, _report(error={"message": "Нет сил"}))

    payload = world.notifier.sent[0]["payload"]
    assert (payload["error_code"], payload["message"]) == (
        "extension_failed",
        "Нет сил",
    )


async def test_the_end_answers_the_card_with_the_button(world: World) -> None:
    request_id = await world.request(telegram_chat_id=USER, telegram_message_id=77)
    world.fake.on(SIMILAR, 200, {"result": {"message": "Готово"}})

    await _start(world, target=TargetRef("request", request_id))

    assert world.notifier.sent[0]["payload"]["reply_to_message_id"] == 77


async def test_an_action_can_ask_to_be_told_always(world: World) -> None:
    actions = manifest()["actions"]
    actions[0]["notify"] = True
    world.fake.manifest = manifest(actions=actions)
    world.fake.on(SIMILAR, 200, {"result": {"message": "Готово"}})
    await world.restart()

    await _start(world, origin="mini_app")

    assert len(world.notifier.sent) == 1


async def test_foreign_and_unknown_jobs_are_unknown(world: World) -> None:
    job = await _start(world)

    assert await world.actions.report("other", job.id, _report(progress=1)) == "unknown"
    assert await world.actions.report("demo", "nope", _report(progress=1)) == "unknown"
    assert await world.actions.previous("other", job.id, 5) is None
    assert await world.actions.job(2, job.id) is None


async def test_silence_ends_a_job_also_after_a_restart(world: World) -> None:
    job = await _start(world)
    await world.restart()

    world.now += timedelta(seconds=299)
    await world.actions.sweep()
    assert world.notifier.sent == []

    world.now += timedelta(seconds=5)
    await world.actions.sweep()
    seen = await world.actions.job(USER, job.id)
    assert seen is not None
    assert (seen.state, seen.error_code) == ("failed", "extension_timeout")
    assert len(world.notifier.sent) == 1
    assert await world.actions.report("demo", job.id, _report(result={})) == "finished"


async def test_a_job_survives_a_restart_and_takes_its_result(world: World) -> None:
    job = await _start(world)
    await world.restart()

    assert await world.actions.report("demo", job.id, _report(result={})) == "taken"


async def test_only_the_latest_finished_jobs_are_kept(world: World) -> None:
    world.fake.on(SIMILAR, 200, {"result": {}})
    jobs = [await _start(world) for _ in range(KEPT_JOBS + 2)]
    foreign = await _start(world, user=2)
    world.fake.on(SIMILAR, 202)
    running = await _start(world)

    await world.actions.sweep()

    left = await world.actions.jobs(USER, "demo", "similar", 100)
    assert [job.id for job in left] == [
        running.id,
        *(job.id for job in reversed(jobs[2:])),
    ]
    assert await world.actions.job(2, foreign.id) is not None


async def test_earlier_results_are_the_same_users(world: World) -> None:
    for number, user in enumerate((USER, 2, USER)):
        world.fake.on(SIMILAR, 200, {"result": {"data": {"n": number}}})
        await _start(world, user=user)
    world.fake.on(SIMILAR, 202)
    job = await _start(world)

    found = await world.actions.previous("demo", job.id, 5)

    assert found is not None and [item.data for item in found] == [{"n": 2}, {"n": 0}]


async def test_a_request_of_one_track_fits_an_action_on_tracks(world: World) -> None:
    actions = manifest()["actions"]
    actions[0]["targets"] = ["track"]
    world.fake.manifest = manifest(actions=actions)
    await world.restart()
    one = await world.request(request_type="track", track_title="song 2")
    album = await world.request()

    job = await _start(world, target=TargetRef("request", one))

    target = world.fake.bodies(SIMILAR)[0]["target"]
    assert (target["kind"], target["title"]) == ("track", "song 2")
    assert target["isrc"] == "RU0000000002"
    assert [track["title"] for track in target["tracks"]] == ["Song 2"]
    # the job still belongs to the request with the card
    assert (job.target_kind, job.target_id) == ("request", one)
    with pytest.raises(ActionError) as refused:
        await _start(world, target=TargetRef("request", album))
    assert refused.value.code == "invalid_request"
