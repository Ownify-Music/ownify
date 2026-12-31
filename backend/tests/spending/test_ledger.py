"""The cost of the calls, the budget of the day, and who is told."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.access.test_people import _call

from app.access.limits import Limits
from app.access.people import People
from app.api.deps import enforce_translation_limit
from app.config import Settings
from app.core.journal import add_reader, working_on
from app.core.problems import ProblemError
from app.db.models import Base
from app.lyrics.llm_client import LlmClient, TokenLimitError
from app.spending.ledger import KEPT_DAYS, Ledger
from app.spending.usage import Usage, Use

ANN, BOB = 7, 8
#: Friday, one in the morning in Moscow
NOW = datetime(2026, 12, 24, 22, 0, tzinfo=UTC)


@pytest.fixture
async def factory(tmp_path: Path) -> AsyncIterator[async_sessionmaker]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ledger.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


class _Server:
    def __init__(self, factory: async_sessionmaker, **settings: Any) -> None:
        self.now = NOW
        self.factory = factory
        self.settings = Settings(
            telegram_allowed_user_ids=f"{ANN},{BOB}",
            telegram_admin_user_ids="",
            tz="Europe/Moscow",
            **{"llm_price_input": 1.0, "llm_price_output": 2.0, **settings},
        )
        self.told: list[tuple[str, dict[str, Any]]] = []
        self.ledger = self.restarted()

    def restarted(self) -> Ledger:
        self.ledger = Ledger(self.settings, self.factory, lambda: self.now)
        self.ledger.tell_admins = self._tell
        return self.ledger

    async def _tell(self, kind: str, request_id: str, payload: dict[str, Any]) -> bool:
        assert request_id == "llm:budget"
        self.told.append((kind, payload))
        return True

    async def spend(self, dollars: float, user: int | None = BOB, **work: Any) -> None:
        with working_on(telegram_user_id=user, **work):
            await self.ledger.add("small", round(dollars * 1_000_000), 0, 5)

    def usage(self) -> Usage:
        return Usage(self.ledger, self.factory, "Europe/Moscow", lambda: self.now)


async def test_the_use_of_a_person_and_of_the_server(factory) -> None:
    server = _Server(factory)
    server.now = NOW - timedelta(days=30)  # November
    await server.ledger.start()
    await server.spend(8)
    server.now = NOW - timedelta(days=5)  # the week before
    await server.spend(4)
    server.now = NOW
    await server.spend(1, request_id="r", track_id=3)
    await server.spend(2, ANN)
    await server.spend(0.5, None, extension="radar")

    own = await server.usage().of_person(BOB)
    assert own["today"] == Use(1, 1_000_000, 1.0)
    assert own["week"] == Use(1, 1_000_000, 1.0)
    assert own["month"] == Use(2, 5_000_000, 5.0)

    everything = await server.usage().of_server(lambda ids: {BOB: "Bob"})
    assert everything["today"].cost_usd == 3.5
    assert everything["spent_today_usd"] == 3.5
    assert [(row["name"], row["use"].cost_usd) for row in everything["people"]] == [
        ("Bob", 5.0),
        (None, 2.0),
    ]
    assert [row["name"] for row in everything["extensions"]] == ["radar"]
    assert everything["models"][0]["use"].calls == 4
    assert (everything["budget_usd"], everything["paused"]) == (None, False)


async def test_without_prices_there_are_tokens_only(factory) -> None:
    server = _Server(factory, llm_price_output=None, llm_daily_budget_usd=1)
    await server.ledger.start()
    await server.spend(5)
    assert (await server.usage().of_person(BOB))["today"] == Use(1, 5_000_000, None)
    assert not server.ledger.paused
    assert server.told == []


async def test_the_budget_warns_once_and_pauses_until_midnight(factory) -> None:
    server = _Server(factory, llm_daily_budget_usd=10)
    await server.ledger.start()
    await server.spend(7)
    assert server.told == []
    await server.spend(1)
    await server.spend(1)
    # a restart forgets neither the sum nor who was told
    await server.restarted().start()
    assert not server.ledger.paused
    await server.spend(1.5)
    await server.spend(1)
    assert [payload["percent"] for _, payload in server.told] == [80, 100]
    assert server.told[1][1] == {
        "percent": 100,
        "spent_usd": pytest.approx(10.5),
        "budget_usd": 10,
    }
    assert server.ledger.paused

    server.now += timedelta(days=1)
    assert not server.ledger.paused
    await server.spend(9)
    assert [payload["percent"] for _, payload in server.told] == [80, 100, 80]


async def test_a_raised_budget_goes_on_and_warns_anew(factory) -> None:
    server = _Server(factory, llm_daily_budget_usd=1)
    await server.ledger.start()
    await server.spend(1)
    server.settings.llm_daily_budget_usd = 10
    assert not server.ledger.paused
    await server.spend(1)
    await server.spend(6)
    assert [payload["percent"] for _, payload in server.told] == [100, 80]


async def test_old_calls_are_forgotten(factory) -> None:
    server = _Server(factory)
    await server.ledger.start()
    await server.spend(1)
    server.now += timedelta(days=KEPT_DAYS + 1)
    await server.restarted().start()
    server.now = NOW
    assert (await server.usage().of_person(BOB))["today"] == Use()


async def test_a_call_that_cannot_be_written_stops_nothing(factory) -> None:
    server = _Server(factory)
    await server.ledger.start()

    def broken() -> Any:
        raise RuntimeError("the database is gone")

    server.ledger._session_factory = broken  # type: ignore[assignment]
    await server.spend(3)
    assert server.ledger.spent_today == 3


async def test_the_client_tells_the_ledger_and_obeys_it(factory) -> None:
    server = _Server(factory, llm_daily_budget_usd=1)
    await server.ledger.start()
    answers = [
        {"usage": {"prompt_tokens": 10, "completion_tokens": 4}},
        # one that does not count, and one that answers nothing but costs
        {},
        {"choices": [], "usage": {"prompt_tokens": 9, "completion_tokens": 0}},
    ]
    text = {"choices": [{"message": {"content": "x" * 40}}]}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**text, **answers.pop(0)})

    events: list[dict[str, Any]] = []
    remove = add_reader(lambda name, fields: events.append({"event": name, **fields}))
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = LlmClient(
        "https://llm.test/v1", "sk", "small", http_client=http, ledger=server.ledger
    )
    try:
        await client.chat_completion("s" * 40, "u" * 40)
        await client.chat_completion("s" * 40, "u" * 40)
        with pytest.raises(Exception, match="no completion content"):
            await client.chat_completion("s" * 40, "u" * 40)
        await server.spend(1)
        with pytest.raises(TokenLimitError):
            await client.chat_completion("s", "u")
    finally:
        remove()
        await http.aclose()
    calls = [(e["prompt_tokens"], e["completion_tokens"]) for e in events]
    assert calls[:3] == [(10, 4), (20, 10), (9, 0)]
    assert events[0]["cost_usd"] == pytest.approx(18 / 1_000_000)


async def test_a_translation_is_refused_while_the_budget_is_spent(factory) -> None:
    server = _Server(factory, llm_daily_budget_usd=1)
    await server.ledger.start()
    people = People(server.settings, factory)
    limits = Limits(server.settings, people, factory, [], budget=server.ledger)
    await enforce_translation_limit(limits, ANN)
    await server.spend(1)
    with pytest.raises(ProblemError) as refused:
        await enforce_translation_limit(limits, ANN)  # an administrator as well
    assert refused.value.code == "translation_paused"


async def test_only_administrators_see_the_server(factory) -> None:
    server = _Server(factory)
    await server.ledger.start()
    await server.spend(1)
    people = People(server.settings, factory)
    for user, sees in ((ANN, True), (BOB, False)):
        answer = await _call(
            people,
            "get",
            f"/usage?telegram_user_id={user}",
            state={"usage": server.usage()},
        )
        assert answer.status_code == 200
        assert (answer.json()["server"] is not None) is sees
    assert answer.json()["own"]["month"] == {
        "calls": 1,
        "tokens": 1_000_000,
        "cost_usd": 1.0,
    }
