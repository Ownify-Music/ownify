"""The settings a container declares: values, limits and both APIs."""

from __future__ import annotations

import httpx
import pytest
from tests.remote.remote_fake import manifest
from tests.remote.world import USER, World

from app.db import repository

API = "/api/v1"
SETTINGS = f"{API}/tma/remote-extensions/demo/settings"


@pytest.fixture
async def api(world: World):  # noqa: ANN201 - an async generator fixture
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=world.app()), base_url="http://test"
    ) as client:
        yield client


async def _choose_russian(world: World) -> None:
    async with world.factory() as session:
        await repository.update_user_settings(
            session, USER, {"interface_language": "ru"}
        )


async def test_the_list_is_in_the_users_language_with_their_values(
    api: httpx.AsyncClient, world: World
) -> None:
    await _choose_russian(world)
    await api.patch(SETTINGS, json={"values": {"mood": "wild", "count": 7}})

    (entry,) = (await api.get(f"{API}/tma/remote-extensions")).json()["items"]

    assert (entry["name"], entry["title"]) == ("demo", "Демо")
    values = {item["key"]: item["value"] for item in entry["settings"]}
    assert values == {"loud": True, "mood": "wild", "count": 7}
    mood = entry["settings"][1]
    # a text without a translation is English
    assert (mood["label"], mood["options"]) == (
        "Настроение",
        [{"value": "calm", "label": "Спокойное"}, {"value": "wild", "label": "Wild"}],
    )
    assert entry["actions"][0] == {
        "id": "similar",
        "label": "Похожее",
        "targets": ["album", "request", "track"],
        "icon": "radar",
    }


@pytest.mark.parametrize(
    "values",
    [
        {"nothing": 1},
        {"loud": "yes"},
        {"loud": 1},
        {"mood": "angry"},
        {"count": 11},
        {"count": True},
        {"loud": False, "count": 2},
    ],
)
async def test_a_value_that_does_not_fit_changes_nothing(
    api: httpx.AsyncClient, world: World, values: dict[str, object]
) -> None:
    refused = await api.patch(SETTINGS, json={"values": values})

    assert (refused.status_code, refused.json()["code"]) == (422, "invalid_setting")
    found = await world.settings.values(USER, world.directory.available()[0])
    assert found == {"loud": True, "mood": "calm", "count": 5}


async def test_null_brings_the_default_back(
    api: httpx.AsyncClient, world: World
) -> None:
    await api.patch(SETTINGS, json={"values": {"count": 7, "loud": False}})

    answer = await api.patch(SETTINGS, json={"values": {"count": None}})

    values = {item["key"]: item["value"] for item in answer.json()["settings"]}
    assert values == {"loud": False, "mood": "calm", "count": 5}
    # a restored default is no longer stored
    async with world.factory() as session:
        row = await repository.get_user_settings(session, USER)
        assert row is not None and row.extension_settings == {"demo": {"loud": False}}


async def test_users_do_not_share_values(api: httpx.AsyncClient) -> None:
    await api.patch(SETTINGS, json={"values": {"count": 7}})

    other = await api.get(
        f"{API}/remote-extensions", params={"telegram_user_id": USER + 1}
    )

    assert other.json()["items"][0]["settings"][2]["value"] == 5


async def test_a_value_the_manifest_no_longer_has_waits(world: World) -> None:
    (old,) = world.directory.available()
    await world.settings.update(USER, old, {"mood": "wild"})
    fields = manifest()["settings"]
    fields[1]["options"][1] = {"value": "loudest", "label": {"en": "Loudest"}}
    world.fake.manifest = manifest(settings=fields)
    await world.restart()
    (new,) = world.directory.available()

    assert (await world.settings.values(USER, new))["mood"] == "calm"
    await world.settings.update(USER, new, {"count": 4})
    assert (await world.settings.values(USER, old))["mood"] == "wild"


async def test_a_container_that_is_down_is_not_offered(
    api: httpx.AsyncClient, world: World
) -> None:
    world.fake.down = True
    await world.directory.refresh_all()
    await world.directory.refresh_all()

    assert (await api.get(f"{API}/tma/remote-extensions")).json() == {"items": []}
    refused = await api.patch(SETTINGS, json={"values": {"count": 7}})
    assert refused.json()["code"] == "extension_unavailable"


async def test_the_bot_changes_values_for_its_user(api: httpx.AsyncClient) -> None:
    answer = await api.patch(
        f"{API}/remote-extensions/demo/settings",
        json={"telegram_user_id": USER, "values": {"loud": False}},
    )

    assert answer.json()["settings"][0]["value"] is False
