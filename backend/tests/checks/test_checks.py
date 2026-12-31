"""The list of checks, the watcher behind it and the core's own checks."""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.access.test_people import _call
from tests.notification_contract import payload_problems

from app.access.people import People
from app.checks.board import OFF, OK, Check, CheckAnswer, CheckBoard, failed, warning
from app.checks.core import CoreChecks
from app.checks.watch import CheckWatch
from app.config import Settings
from app.db.models import Base

ANN, BOB = 7, 8
NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'checks.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


def _check(name: str, answer: Any, **options: Any) -> Check:
    async def ask() -> CheckAnswer:
        value = answer() if callable(answer) else answer
        if isinstance(value, Exception):
            raise value
        return value

    return Check(name, ask, **options)


# ─── The board ───────────────────────────────────────────────────────────────


async def test_every_check_answers_even_a_broken_one() -> None:
    async def hang() -> CheckAnswer:
        await asyncio.sleep(5)
        return OK

    def broken() -> list[Check]:
        raise RuntimeError("no list")

    board = CheckBoard(
        [
            (None, lambda: [_check("good", OK), _check("bad", RuntimeError("no"))]),
            ("radar", lambda: [Check("slow", hang)]),
            ("other", broken),
        ],
        timeout=0.05,
    )
    results = await board.look()
    assert [(r.key, r.answer.state, r.answer.code) for r in results] == [
        ("good", "ok", None),
        ("bad", "failed", "unexpected"),
        ("radar.slow", "failed", "no_answer"),
    ]


async def test_an_answer_is_used_again_while_it_is_fresh() -> None:
    now, asked = [100.0], []
    board = CheckBoard(
        [(None, lambda: [_check("one", lambda: asked.append(1) or OK)])],
        clock=lambda: now[0],
    )
    await board.look(60)
    now[0] += 50
    await board.look(60)
    assert len(asked) == 1
    await board.look()
    now[0] += 61
    await board.look(60)
    assert len(asked) == 3


async def test_two_who_ask_at_once_wait_for_one_look() -> None:
    asked = []

    async def ask() -> CheckAnswer:
        asked.append(1)
        await asyncio.sleep(0.05)
        return OK

    board = CheckBoard([(None, lambda: [Check("one", ask)])])
    await asyncio.gather(board.look(60), board.look(60))
    assert len(asked) == 1


# ─── The watcher ─────────────────────────────────────────────────────────────


class _Watched:
    """A watcher over one check whose answer the test sets."""

    def __init__(self, factory: async_sessionmaker) -> None:
        self.factory = factory
        self.answer: CheckAnswer = OK
        self.checks = [
            _check("navidrome", lambda: self.answer, label="Navidrome", watched=True),
            _check("disk", failed("disk_low")),  # shown only
        ]
        self.now = NOW
        self.reached = True
        self.told: list[tuple[str, str, dict[str, Any]]] = []
        self.restart()

    def restart(self) -> None:
        board = CheckBoard([(None, lambda: self.checks)])
        self.watch = CheckWatch(board, self.factory, self._tell, 5, lambda: self.now)

    async def _tell(self, kind: str, request_id: str, payload: Any) -> bool:
        assert payload_problems(kind, payload) == []
        self.told.append((kind, request_id, payload))
        return self.reached

    async def look(self, *answers: CheckAnswer) -> list[str]:
        self.told.clear()
        for answer in answers:
            self.answer = answer
            await self.watch.look()
            self.now += timedelta(minutes=5)
        return [kind for kind, _, _ in self.told]


DOWN = failed("navidrome_unavailable")


async def test_the_second_failure_in_a_row_is_told_once(factory) -> None:
    server = _Watched(factory)
    assert await server.look(DOWN, OK, DOWN, OK) == []
    assert await server.look(DOWN, DOWN, DOWN, DOWN) == ["service_degraded"]
    assert server.told[0][1:] == (
        "check:navidrome",
        {
            "check": "navidrome",
            "label": "Navidrome",
            "extension": None,
            "code": "navidrome_unavailable",
            "params": {},
        },
    )
    server.restart()  # a new process knows what is down
    assert await server.look(DOWN, DOWN, DOWN) == []
    assert await server.look(OK, OK) == ["service_recovered"]
    assert server.told[0][2]["minutes"] == 30


async def test_what_was_not_delivered_is_told_again(factory) -> None:
    server = _Watched(factory)
    server.reached = False
    assert await server.look(DOWN, DOWN, DOWN) == ["service_degraded"] * 2
    server.reached = True
    assert await server.look(DOWN) == ["service_degraded"]
    assert await server.look(warning("translation_paused")) == ["service_recovered"]


async def test_a_check_that_is_gone_did_not_recover(factory) -> None:
    server = _Watched(factory)
    await server.look(DOWN, DOWN)
    checks, server.checks = server.checks, []
    assert await server.look(OK) == []
    server.checks = checks
    assert await server.look(OK) == []


# ─── The core's checks ───────────────────────────────────────────────────────


class _Core:
    """The core's checks over fakes; ``sites`` answers by host."""

    def __init__(self, tmp_path: Path, factory: async_sessionmaker, **settings: Any):
        self.sites: dict[str, int] = {}
        self.login: bool | None = True
        self.newest: Path | None = tmp_path / "archive"
        self.newest.write_bytes(b"x")
        os.utime(self.newest, (NOW.timestamp(), NOW.timestamp()))
        self.low = False
        self.settings = Settings(**{"llm_api_key": "sk", **settings})

        def answer(request: httpx.Request) -> httpx.Response:
            status = self.sites.get(request.url.host, 200)
            if not status:
                raise httpx.ConnectError("refused")
            return httpx.Response(status)

        async def accepts() -> bool | None:
            return self.login

        self.state = SimpleNamespace(
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(answer)),
            session_factory=factory,
            navidrome_client=SimpleNamespace(
                username="u", password="p", accepts_login=accepts
            ),
            lyrics_provider=SimpleNamespace(providers=()),
            storage=SimpleNamespace(warn_below=1, is_low=lambda: self.low),
            backup_service=SimpleNamespace(newest=lambda: self.newest),
            backup_care=self,
            ledger=SimpleNamespace(paused=False, prices=SimpleNamespace(known=False)),
        )

    # the care of the backups
    copies_offsite = True
    unreadable = False
    problem: str | None = None

    async def last_test_failed(self) -> bool:
        return self.unreadable

    async def offsite_problem(self) -> str | None:
        return self.problem

    async def look(self) -> dict[str, tuple[str, str | None]]:
        checks = CoreChecks(self.state, self.settings, lambda: NOW)
        return {
            r.name: (str(r.answer.state), r.answer.code)
            for r in await CheckBoard([(None, checks)]).look()
        }


async def test_everything_works(tmp_path: Path, factory) -> None:
    found = await _Core(tmp_path, factory).look()
    assert set(found.values()) == {("ok", None)}
    assert list(found) == [
        "bot",
        "database",
        "navidrome",
        "translation",
        "lyrics",
        "disk",
        "backups",
        "offsite",
    ]


async def test_what_does_not_work(tmp_path: Path, factory) -> None:
    core = _Core(tmp_path, factory, llm_base_url="https://llm.example/v1")
    core.login = None
    core.sites = {
        "tg_bot": 0,
        "llm.example": 401,
        **dict.fromkeys(
            [
                "apic-desktop.musixmatch.com",
                "lrclib.net",
                "music.163.com",
                "www.megalobiz.com",
                "genius.com",
            ],
            503,
        ),
    }
    core.low = True
    core.newest = None
    core.problem = "offsite_failed"
    core.state.session_factory = lambda: 1 / 0
    assert await core.look() == {
        "bot": ("failed", "no_answer"),
        "database": ("failed", "database_not_writable"),
        "navidrome": ("failed", "navidrome_unavailable"),
        "translation": ("failed", "llm_key_rejected"),
        "lyrics": ("failed", "lyrics_no_answer"),
        "disk": ("warning", "disk_low"),
        "backups": ("warning", "backup_missing"),
        "offsite": ("failed", "offsite_failed"),
    }


@pytest.mark.parametrize(
    ("settings", "status", "paused", "expected"),
    [
        ({"lyrics_translation_enabled": False}, 200, False, ("off", None)),
        ({"llm_api_key": ""}, 200, False, ("warning", "llm_no_key")),
        ({}, 500, False, ("failed", "llm_no_answer")),
        # a server without a list of models still answers
        ({}, 404, False, ("ok", None)),
        ({"llm_daily_budget_usd": 1}, 200, False, ("warning", "budget_without_prices")),
        ({}, 200, True, ("warning", "translation_paused")),
    ],
)
async def test_the_language_model(
    tmp_path: Path, factory, settings: Any, status: int, paused: bool, expected: Any
) -> None:
    core = _Core(tmp_path, factory, llm_base_url="https://llm.example/v1", **settings)
    core.sites = {"llm.example": status}
    core.state.ledger.paused = paused
    assert (await core.look())["translation"] == expected


async def test_logins_backups_and_the_chosen_provider(tmp_path: Path, factory) -> None:
    core = _Core(tmp_path, factory)
    core.unreadable = True
    assert (await core.look())["backups"] == ("failed", "backup_unreadable")
    core.copies_offsite = False
    assert (await core.look())["offsite"] == ("off", None)
    core.login = False
    core.state.lyrics_provider.providers = ("lrclib",)
    core.sites = {"lrclib.net": 0}
    old = (NOW - timedelta(days=3)).timestamp()
    os.utime(core.newest, (old, old))
    found = await core.look()
    assert found["navidrome"] == ("failed", "navidrome_login_rejected")
    assert found["lyrics"] == ("failed", "lyrics_no_answer")
    assert found["backups"] == ("warning", "backup_missing")
    core.state.navidrome_client.password = ""
    assert (await core.look())["navidrome"] == ("failed", "navidrome_no_login")


# ─── The API ─────────────────────────────────────────────────────────────────


async def test_only_administrators_look(factory) -> None:
    settings = Settings(
        telegram_allowed_user_ids=f"{ANN},{BOB}", telegram_admin_user_ids=""
    )
    people = People(settings, factory)
    board = CheckBoard(
        [
            (None, lambda: [_check("one", OK), _check("two", failed("disk_low"))]),
            ("radar", lambda: [_check("three", OFF), _check("four", warning("x"))]),
        ]
    )
    state = {"check_board": board}
    refused = await _call(
        people, "post", f"/checks?telegram_user_id={BOB}", state=state
    )
    assert refused.json()["code"] == "admin_only"
    for method, path in (
        ("post", f"/checks?telegram_user_id={ANN}"),
        ("get", "/tma/checks"),
        ("post", "/tma/checks"),
    ):
        answer = (await _call(people, method, path, state=state)).json()
        assert answer["problems"] == 2
        assert answer["items"][3] == {
            "name": "four",
            "label": None,
            "extension": "radar",
            "state": "warning",
            "code": "x",
            "params": {},
        }
