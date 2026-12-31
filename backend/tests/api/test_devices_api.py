"""Signing in outside Telegram, and the three ways a call says whose it is."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, NamedTuple

import httpx
import pytest
from tests.access.devices_world import World
from tests.api.tma_world import ALLOWED_ID, DbEnv, auth_headers, init_data

from app.access.people import People
from app.api.sessions import COOKIE
from app.config import get_settings
from app.core.problems import register_problem_handlers

PAGE = {"X-Ownify-App": "1", "Origin": "https://music.example"}
TMA = "/api/v1/tma"
TOKEN = {"X-Internal-Token": "secret"}


class Api(NamedTuple):
    client: httpx.AsyncClient
    world: World

    async def sign_in(self, kind: str = "program", **headers: str) -> httpx.Response:
        code = (await self.world.devices.new_code(ALLOWED_ID)).code
        body = {"code": code, "name": "Firefox on Linux", "kind": kind}
        return await self.client.post(f"{TMA}/sign-in", json=body, headers=headers)

    async def status(self, **headers: str) -> int:
        answer = await self.client.get(f"{TMA}/devices", headers=headers)
        return answer.status_code


@pytest.fixture
async def api(db_env: DbEnv, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Api]:
    monkeypatch.setenv("BACKEND_INTERNAL_TOKEN", "secret")
    get_settings.cache_clear()
    register_problem_handlers(db_env.app)
    people = People(get_settings(), db_env.factory)
    await people.load()
    world = World(db_env.factory, people)
    db_env.app.state.people = people
    db_env.app.state.devices = world.devices
    yield Api(db_env.client, world)
    await world.tasks.shutdown()


async def test_a_program(api: Api) -> None:
    made = (await api.sign_in()).json()
    bearer = {"Authorization": f"Bearer {made['token']}"}
    [device] = (await api.client.get(f"{TMA}/devices", headers=bearer)).json()["items"]
    assert device["id"] == made["device_id"] and device["current"]

    # a program is no page: it needs nothing else to change something
    gone = await api.client.post(f"{TMA}/sign-out", headers=bearer)
    assert gone.status_code == 204
    assert await api.status(**bearer) == 401


async def test_a_browser(api: Api) -> None:
    answer = await api.sign_in("browser", **PAGE)
    assert answer.status_code == 204 and not answer.content
    cookie = answer.headers["set-cookie"]
    for part in ("HttpOnly", "SameSite=strict", "Path=/api/v1/tma", "Secure"):
        assert part in cookie
    token = cookie.partition("=")[2].partition(";")[0]
    cookies = {"Cookie": f"{COOKIE}={token}"}

    assert await api.status(**cookies) == 200
    for headers in (
        {},
        {"X-Ownify-App": "0"},
        {**PAGE, "Sec-Fetch-Site": "cross-site"},
        {**PAGE, "Sec-Fetch-Site": "same-site"},
    ):
        foreign = await api.client.post(
            f"{TMA}/sign-out", headers={**cookies, **headers}
        )
        assert (foreign.status_code, foreign.json()["code"]) == (403, "foreign_page")
    assert await api.status(**cookies) == 200

    own = {**cookies, **PAGE, "Sec-Fetch-Site": "same-origin"}
    out = await api.client.post(f"{TMA}/sign-out", headers=own)
    assert f'{COOKIE}=""' in out.headers["set-cookie"]
    assert await api.status(**cookies) == 401


@pytest.mark.parametrize(
    ("headers", "status", "secure"),
    [
        ({"Origin": "http://localhost:8088"}, 204, False),
        ({"Origin": "http://[::1]:8088"}, 204, False),
        ({"Origin": "http://192.168.1.5:8088"}, 400, False),
        # a browser that hides the page, behind a proxy that says how it came
        ({"Origin": "null", "X-Forwarded-Proto": "https"}, 204, True),
        ({"Host": "music.example"}, 400, False),
        ({"Host": "127.0.0.1:8088"}, 204, False),
    ],
)
async def test_a_cookie_does_not_travel_in_the_open(
    api: Api, headers: dict[str, str], status: int, secure: bool
) -> None:
    answer = await api.sign_in("browser", **{"X-Ownify-App": "1", **headers})
    assert answer.status_code == status
    if status == 204:
        assert ("Secure" in answer.headers["set-cookie"]) is secure
    else:
        assert answer.json()["code"] == "insecure_address"
        # and the code still works
        assert await api.world.devices.all_of(ALLOWED_ID) == []


async def test_another_site_signs_nobody_in(api: Api) -> None:
    assert (await api.sign_in("browser")).json()["code"] == "foreign_page"


async def test_the_first_way_counts(api: Api) -> None:
    token = (await api.sign_in()).json()["token"]
    good = {
        "X-Telegram-Init-Data": init_data(),
        "Authorization": f"Bearer {token}",
        "Cookie": f"{COOKIE}={token}",
    }
    bad = {
        "X-Telegram-Init-Data": init_data(hash_override="0" * 64),
        "Authorization": "Bearer nonsense",
        "Cookie": f"{COOKIE}=nonsense",
    }
    order = list(good)
    for name in order:
        assert await api.status(**{name: good[name]}) == 200
        assert await api.status(**{name: bad[name]}) == 401
    for first, second in ((0, 1), (0, 2), (1, 2)):
        one, two = order[first], order[second]
        assert await api.status(**{one: good[one], two: bad[two]}) == 200
        assert await api.status(**{one: bad[one], two: good[two]}) == 401
    # the password of a proxy is not ours
    basic = {"Authorization": "Basic YTpi", "Cookie": good["Cookie"]}
    assert await api.status(**basic) == 200


async def test_a_session_makes_no_sessions(api: Api) -> None:
    token = (await api.sign_in()).json()["token"]
    url = f"{TMA}/devices/codes"
    refused = await api.client.post(url, headers={"Authorization": f"Bearer {token}"})
    assert (refused.status_code, refused.json()["code"]) == (403, "telegram_only")
    made = await api.client.post(url, headers=auth_headers())
    assert made.status_code == 201 and len(made.json()["code"]) == 9


async def test_wrong_codes_and_other_peoples_devices(api: Api) -> None:
    wrong = await api.client.post(
        f"{TMA}/sign-in", json={"code": "ABCD-2345", "kind": "program"}
    )
    assert (wrong.status_code, wrong.json()["code"]) == (401, "code_invalid")
    gone = await api.client.delete(f"{TMA}/devices/nobodys", headers=auth_headers())
    assert (gone.status_code, gone.json()["code"]) == (404, "device_not_found")


async def test_the_person_of_a_session(api: Api) -> None:
    """Nothing is known of them but what Telegram said last."""
    await api.world.people.remember(ALLOWED_ID, "Ann B", "ann")
    token = (await api.sign_in()).json()["token"]
    bearer = {"Authorization": f"Bearer {token}"}
    me = (await api.client.get(f"{TMA}/me", headers=bearer)).json()["user"]
    assert (me["id"], me["first_name"], me["username"]) == (ALLOWED_ID, "Ann B", "ann")
    assert api.world.people.name_of(ALLOWED_ID) == "Ann B"


async def test_the_routes_of_the_bot(api: Api) -> None:
    who: dict[str, Any] = {"telegram_user_id": ALLOWED_ID}
    code = await api.client.post("/api/v1/devices/codes", json=who, headers=TOKEN)
    made = await api.client.post(
        f"{TMA}/sign-in",
        json={"code": code.json()["code"], "name": "ctl", "kind": "program"},
        headers={"X-Ownify-Gateway": "1", "X-Real-IP": "192.0.2.7"},
    )
    listed = await api.client.get("/api/v1/devices", params=who, headers=TOKEN)
    [device] = listed.json()["items"]
    assert (device["name"], device["current"]) == ("ctl", False)
    assert device["last_address"] == "192.0.2.7"
    url = f"/api/v1/devices/{made.json()['device_id']}"
    for expected in (204, 404):
        ended = await api.client.delete(url, params=who, headers=TOKEN)
        assert ended.status_code == expected
