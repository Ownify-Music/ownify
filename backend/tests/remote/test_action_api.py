"""The routes of the actions: the bot's, the Mini App's and the containers'."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from tests.remote.remote_fake import TOKEN, exchange_problems, mounted
from tests.remote.world import USER, World

from app.config import Settings
from app.core.rate_limiter import RateLimiter

API = "/api/v1"
TARGET = {"kind": "album", "id": "al-1"}
START = f"{API}/remote-extensions/demo/actions/similar"
TMA_START = f"{API}/tma/remote-extensions/demo/actions/similar"


@pytest.fixture
async def api(world: World) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=world.app()), base_url="http://test"
    ) as client:
        yield client


async def _container(
    api: httpx.AsyncClient, method: str, path: str, body: Any = None, token: str = TOKEN
) -> httpx.Response:
    """A call of the container; both sides must keep to the contract."""
    answer = await api.request(
        method, path, json=body, headers={"X-Extension-Token": token}
    )
    if mounted() and answer.status_code not in (401, 422):
        content = answer.json() if answer.content else None
        assert (
            exchange_problems(
                "container",
                method,
                path.split("?")[0],
                body,
                answer.status_code,
                content,
            )
            == []
        )
    return answer


async def test_the_way_of_a_job_through_the_api(api: httpx.AsyncClient) -> None:
    started = (await api.post(TMA_START, json={"target": TARGET})).json()
    assert started["state"] == "running"
    path = f"{API}/extension/jobs/{started['id']}"

    assert (await _container(api, "POST", path, {"progress": 10})).status_code == 204
    result = {"message": "Да", "data": {"n": 1}, "open": {"path": "/demo"}}
    assert (await _container(api, "POST", path, {"result": result})).status_code == 204
    assert (await _container(api, "POST", path, {"progress": 20})).status_code == 409

    job = (await api.get(f"{API}/tma/extension-jobs/{started['id']}")).json()
    assert (job["state"], job["message"], job["data"], job["open_path"]) == (
        "done",
        "Да",
        {"n": 1},
        "/demo",
    )
    latest = await api.get(
        f"{API}/tma/remote-extensions/demo/jobs", params={"action": "similar"}
    )
    assert latest.json() == {"items": [job]}


async def test_the_bot_starts_for_its_user(
    api: httpx.AsyncClient, world: World
) -> None:
    body = {"telegram_user_id": USER, "target": TARGET, "params": {}}

    started = (await api.post(START, json=body)).json()

    job = await world.actions.job(USER, started["id"])
    assert job is not None and (job.origin, job.notify) == ("bot", True)


async def test_a_container_needs_its_token(api: httpx.AsyncClient) -> None:
    started = (await api.post(TMA_START, json={"target": TARGET})).json()
    path = f"{API}/extension/jobs/{started['id']}"

    for token in ("", "wrong"):
        refused = await _container(api, "POST", path, {"progress": 1}, token)
        assert refused.status_code == 401
        assert refused.json()["code"] == "auth_invalid"
    unknown = await _container(
        api, "POST", f"{API}/extension/jobs/nope", {"progress": 1}
    )
    assert unknown.status_code == 404


async def test_a_job_shows_earlier_results(api: httpx.AsyncClient) -> None:
    first = (await api.post(TMA_START, json={"target": TARGET})).json()
    path = f"{API}/extension/jobs/{first['id']}"
    await _container(api, "POST", path, {"result": {"data": {"n": 1}}})
    second = (await api.post(TMA_START, json={"target": TARGET})).json()

    path = f"{API}/extension/jobs/{second['id']}/previous?limit=3"
    answer = await _container(api, "GET", path)

    assert [item["data"] for item in answer.json()["results"]] == [{"n": 1}]


@pytest.mark.parametrize(
    "report",
    [
        {"progress": 101},
        {"result": {}, "error": {"message": "x"}},
        {"result": {"open": {"path": "//evil.org"}}},
        {"result": {"open": {"path": "/../x"}}},
        {"result": {"message": "x" * 3501}},
        {"result": {"data": {"text": "x" * 256 * 1024}}},
    ],
)
async def test_a_wrong_report_is_refused(
    api: httpx.AsyncClient, report: dict[str, Any]
) -> None:
    started = (await api.post(TMA_START, json={"target": TARGET})).json()

    path = f"{API}/extension/jobs/{started['id']}"

    assert (await _container(api, "POST", path, report)).status_code == 422


@pytest.mark.parametrize(
    ("url", "body", "status", "code"),
    [
        (TMA_START, {}, 422, "invalid_request"),
        (TMA_START.replace("demo", "nope"), {}, 503, "extension_unavailable"),
        (
            TMA_START,
            {"target": {"kind": "album", "id": "al-9"}},
            404,
            "library_item_not_found",
        ),
        (
            TMA_START,
            {"target": {"kind": "request", "id": "x"}},
            404,
            "request_not_found",
        ),
        (TMA_START, {"target": {"kind": "shelf", "id": "x"}}, 422, "invalid_request"),
    ],
)
async def test_refusals_carry_codes(
    api: httpx.AsyncClient, url: str, body: dict[str, Any], status: int, code: str
) -> None:
    refused = await api.post(url, json=body)

    assert (refused.status_code, refused.json()["code"]) == (status, code)


async def test_anothers_job_is_not_found(api: httpx.AsyncClient) -> None:
    body = {"telegram_user_id": 2, "target": TARGET}
    foreign = (await api.post(START, json=body)).json()

    assert (
        await api.get(f"{API}/tma/extension-jobs/{foreign['id']}")
    ).status_code == 404


async def test_starts_are_limited_per_user(world: World) -> None:
    app = world.app()
    app.state.rate_limiter = RateLimiter(
        Settings(_env_file=None, RATE_LIMIT_ACTIONS="1/minute")
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.post(TMA_START, json={"target": TARGET})).is_success
        refused = await client.post(TMA_START, json={"target": TARGET})

    assert refused.status_code == 429
