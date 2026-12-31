"""Which containers are used and what the core knows about them."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from tests.remote.remote_fake import ADDRESS, TOKEN, RemoteFake, manifest

from app.api.deps import verify_tma_user
from app.api.v1.router import router as v1_router
from app.health import router as health_router
from app.remote import directory as directory_module
from app.remote.client import MAX_RESULT_BYTES
from app.remote.directory import RemoteDirectory, configured_addresses

URL = "http://demo:8100"


def test_a_container_needs_its_name_an_address_and_a_token(caplog: Any) -> None:
    env = {
        "ENABLED_EXTENSIONS": "demo,folder,quiet",
        "EXTENSION_DEMO_URL": f"{URL}/",
        "EXTENSION_DEMO_TOKEN": TOKEN,
        "EXTENSION_QUIET_URL": "http://quiet:1",
        "EXTENSION_OFF_URL": "http://off:1",
        "EXTENSION_OFF_TOKEN": "x",
    }

    assert configured_addresses(env) == [ADDRESS]
    assert "EXTENSION_QUIET_TOKEN is empty" in caplog.text


async def test_the_manifest_is_read_and_kept() -> None:
    fake = RemoteFake()

    directory = await fake.directory()

    found = directory.manifest("demo")
    assert found is not None and found.title["ru"] == "Демо"
    assert directory.available() == [found]
    assert directory.reachability() == {"demo": True}
    assert fake.problems == []


@pytest.mark.parametrize(
    "broken",
    [
        manifest(protocol=2),
        manifest(name="other"),
        manifest(title={"ru": "Демо"}),
        manifest(title={"en": "x" * 31}),
        manifest(needs=["shell"]),
        manifest(events=["everything"]),
        manifest(actions=[{"id": "Bad Id", "label": {"en": "A"}}]),
        manifest(actions=[{"id": "a", "label": {"en": "A"}}] * 2),
        manifest(
            settings=[
                {
                    "key": "n",
                    "type": "number",
                    "label": {"en": "N"},
                    "default": 9,
                    "min": 1,
                    "max": 5,
                }
            ]
        ),
        manifest(
            settings=[
                {
                    "key": "s",
                    "type": "select",
                    "label": {"en": "S"},
                    "default": "c",
                    "options": [
                        {"value": "a", "label": {"en": "A"}},
                        {"value": "b", "label": {"en": "B"}},
                    ],
                }
            ]
        ),
        ["not", "an", "object"],
        b"<html>",
        b" " * (MAX_RESULT_BYTES + 1),
    ],
)
async def test_a_wrong_manifest_is_refused_as_a_whole(broken: Any) -> None:
    fake = RemoteFake()
    directory = await fake.directory()
    fake.lenient, fake.manifest = True, broken

    await directory.refresh_all()

    assert directory.manifest("demo") is None
    assert directory.names == ["demo"]


async def test_unknown_fields_are_ignored() -> None:
    fake = RemoteFake()
    fake.lenient, fake.manifest = True, manifest(homepage="https://example.org")

    assert (await fake.directory()).manifest("demo") is not None


async def test_one_missed_answer_is_forgiven_two_are_not() -> None:
    fake = RemoteFake()
    directory = await fake.directory()
    fake.down = True

    await directory.refresh_all()
    assert directory.manifest("demo") is not None
    await directory.refresh_all()
    assert directory.manifest("demo") is None

    fake.down = False
    await directory.refresh_all()
    assert directory.manifest("demo") is not None


async def test_trouble_is_logged_once(caplog: Any) -> None:
    fake = RemoteFake()
    fake.down = True
    directory = RemoteDirectory(fake.client(), [ADDRESS])

    for _ in range(3):
        await directory.refresh_all()

    assert caplog.text.count("does not answer") == 1


async def test_a_failed_call_is_followed_by_a_look_at_the_manifest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(directory_module, "RETRY_SECONDS", 60.0)
    fake = RemoteFake()
    directory = RemoteDirectory(fake.client(), [ADDRESS])
    running = asyncio.create_task(directory.run())
    while directory.manifest("demo") is None:
        await asyncio.sleep(0)
    fake.down = True

    directory.report_failure("demo")
    async with asyncio.timeout(2):
        while directory.manifest("demo") is not None:
            await asyncio.sleep(0)
    running.cancel()


async def test_a_token_names_its_container_only() -> None:
    directory = await RemoteFake().directory()

    assert directory.name_of_token(TOKEN) == "demo"
    for wrong in (None, "", "demo", TOKEN + "x"):
        assert directory.name_of_token(wrong) is None


async def test_the_mini_app_hears_of_a_container_like_of_any_module() -> None:
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[verify_tma_user] = lambda: None
    app.state.remote_directory = await RemoteFake().directory()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        answer = await client.get("/api/v1/tma/extensions")

    assert answer.json() == {"enabled": ["demo"], "operations": []}


async def test_health_tells_whether_a_container_answers() -> None:
    fake = RemoteFake()
    app = FastAPI()
    app.include_router(health_router)
    app.state.http_client = fake.http()
    app.state.remote_directory = await fake.directory()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        answer = (await client.get("/health")).json()

    assert answer["status"] == "ok"
    assert answer["demo_reachable"] is True
