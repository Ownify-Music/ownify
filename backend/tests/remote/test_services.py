"""What the core does for a container: the language model and the library."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import date
from typing import Any

import httpx
import pytest
from tests.remote.remote_fake import TOKEN, exchange_problems, manifest, mounted
from tests.remote.world import World

from app.config import Settings
from app.core.errors import ExternalServiceError
from app.lyrics.llm_client import LlmClient
from app.remote.llm import RemoteLlm

API = "/api/v1/extension"
ASK = {"system": "You know music", "user": "Name a song"}


class _Model:
    """An OpenAI-compatible server."""

    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []
        self.status = 200

    def respond(self, request: httpx.Request) -> httpx.Response:
        self.bodies.append(json.loads(request.content))
        return httpx.Response(
            self.status, json={"choices": [{"message": {"content": "Zvezda"}}]}
        )


class _Container:
    """Calls the core as the container does and checks both sides."""

    def __init__(self, world: World) -> None:
        self.app = world.app()
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://test"
        )

    async def call(self, method: str, path: str, body: Any = None) -> httpx.Response:
        answer = await self.client.request(
            method, f"{API}{path}", json=body, headers={"X-Extension-Token": TOKEN}
        )
        if mounted() and answer.status_code != 422:
            plain = f"{API}{path.split('?')[0]}"
            assert (
                exchange_problems(
                    "container",
                    method,
                    plain,
                    body,
                    answer.status_code,
                    answer.json(),
                )
                == []
            )
        return answer


@pytest.fixture
async def container(world: World) -> AsyncIterator[_Container]:
    created = _Container(world)
    yield created
    await created.client.aclose()


@pytest.fixture
def model() -> _Model:
    return _Model()


def _llm(model: _Model, **env: Any) -> RemoteLlm:
    settings = Settings(_env_file=None, **{"LLM_API_KEY": "k", **env})
    client = LlmClient(
        "http://llm/v1",
        settings.llm_api_key,
        "m",
        httpx.AsyncClient(transport=httpx.MockTransport(model.respond)),
        max_retries=0,
        daily_call_limit=settings.llm_daily_call_limit,
    )
    return RemoteLlm(client, settings)


async def test_the_model_answers_through_the_core(
    container: _Container, model: _Model
) -> None:
    container.app.state.remote_llm = _llm(model)

    answer = await container.call("POST", "/llm", {**ASK, "temperature": 0.9})

    assert answer.json() == {"text": "Zvezda"}
    sent = model.bodies[0]
    assert [message["content"] for message in sent["messages"]] == list(ASK.values())
    assert (sent["temperature"], sent["max_tokens"]) == (0.9, 2000)


@pytest.mark.parametrize("name", ["EXTENSION_LLM_DAILY_LIMIT", "LLM_DAILY_CALL_LIMIT"])
async def test_both_daily_limits_hold(
    container: _Container, model: _Model, name: str
) -> None:
    container.app.state.remote_llm = _llm(model, **{name: 1})

    assert (await container.call("POST", "/llm", ASK)).status_code == 200
    refused = await container.call("POST", "/llm", ASK)

    assert (refused.status_code, refused.json()["code"]) == (429, "llm_limit_reached")
    assert len(model.bodies) == 1


async def test_the_limit_starts_again_the_next_day(model: _Model) -> None:
    from app.lyrics.llm_client import LlmCallLimitError
    from app.remote.protocol import LlmRequest

    today = [date(2026, 12, 24)]
    llm = _llm(model, EXTENSION_LLM_DAILY_LIMIT=1)
    llm._clock = lambda: today[0]
    request = LlmRequest(**ASK)

    await llm.answer("demo", request)
    with pytest.raises(LlmCallLimitError):
        await llm.answer("demo", request)
    # another container has a limit of its own
    assert await llm.answer("other", request)
    today[0] = date(2026, 12, 25)
    assert await llm.answer("demo", request)


async def test_without_a_key_and_without_an_answer(
    container: _Container, model: _Model
) -> None:
    container.app.state.remote_llm = _llm(model, LLM_API_KEY="")
    refused = await container.call("POST", "/llm", ASK)
    assert (refused.status_code, refused.json()["code"]) == (503, "llm_unavailable")
    assert model.bodies == []

    container.app.state.remote_llm = _llm(model)
    model.status = 500
    assert (await container.call("POST", "/llm", ASK)).status_code == 502


async def test_a_prompt_has_a_limit(container: _Container, model: _Model) -> None:
    container.app.state.remote_llm = _llm(model)

    for wrong in ({**ASK, "user": "x" * 70_000}, {**ASK, "max_tokens": 9000}):
        assert (await container.call("POST", "/llm", wrong)).status_code == 422


async def test_only_named_services_are_open(world: World, model: _Model) -> None:
    world.fake.manifest = manifest(needs=[])
    await world.restart()
    container = _Container(world)
    container.app.state.remote_llm = _llm(model)

    for method, path, body in (
        ("POST", "/llm", ASK),
        ("GET", "/library/played", None),
        ("GET", "/library/albums/al-1", None),
        ("POST", "/library/lookup", {"tracks": []}),
    ):
        refused = await container.call(method, path, body)
        assert (refused.status_code, refused.json()["code"]) == (
            403,
            "extension_not_permitted",
        )
    await container.client.aclose()


async def test_the_library_for_a_container(container: _Container) -> None:
    played = (await container.call("GET", "/library/played?days=7&limit=5")).json()
    assert [track["title"] for track in played["tracks"]] == ["Song 2", "Song 1"]
    assert played["tracks"][0]["plays"] == 2

    album = (await container.call("GET", "/library/albums/al-1")).json()
    assert (album["name"], album["year"], album["genre"]) == ("Night", 1986, "Rock")
    assert [track["title"] for track in album["tracks"]] == ["Song 1", "Song 2"]
    assert (await container.call("GET", "/library/albums/al-9")).status_code == 404

    body = {
        "tracks": [
            {"artist": "Kino", "title": "Song 1"},
            {"artist": "Kino", "title": "Song 9"},
        ]
    }
    found = await container.call("POST", "/library/lookup", body)
    assert found.json() == {"found": ["al-1", None]}
    # the Mini App asks the same way
    same = await container.client.post("/api/v1/tma/library/lookup", json=body)
    assert same.json() == found.json()


async def test_a_library_that_is_down(container: _Container, world: World) -> None:
    world.navidrome.down = True

    for method, path, body in (
        ("GET", "/library/played", None),
        ("GET", "/library/albums/al-1", None),
        (
            "POST",
            "/library/lookup",
            {"tracks": [{"artist": "Kino", "title": "Song 1"}]},
        ),
    ):
        assert (await container.call(method, path, body)).status_code == 502
    with pytest.raises(ExternalServiceError):
        await world.navidrome.get_song("s1")


async def test_a_container_that_missed_a_look_may_still_ask(
    container: _Container, world: World, model: _Model
) -> None:
    container.app.state.remote_llm = _llm(model)
    world.fake.down = True
    await world.directory.refresh_all()
    await world.directory.refresh_all()

    assert (await container.call("POST", "/llm", ASK)).status_code == 200
