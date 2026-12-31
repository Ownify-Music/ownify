"""`/cost`, `/doctor`, `/coverage`: their answers and refusals."""

from types import SimpleNamespace
from typing import Any

from tests.contract import check_response
from tests.refusals import refused

from app.core.backend_client import BackendError
from app.core.messages import msg_estimate, render_backend_error
from app.features.monitoring.handlers import on_cost, on_coverage, on_doctor

USER_ID = 123


def _use(calls: int, tokens: int, cost: float | None) -> dict[str, Any]:
    return {"calls": calls, "tokens": tokens, "cost_usd": cost}


def _periods(*uses: dict[str, Any]) -> dict[str, Any]:
    return dict(zip(("today", "week", "month"), uses, strict=True))


OWN = _periods(_use(1, 1000, 0.004), _use(2, 3000, 0.02), _use(9, 20_000, 1.5))


class _Message:
    def __init__(self) -> None:
        self.from_user = SimpleNamespace(id=USER_ID)
        self.text = "/x"
        self.answers: list[str] = []

    async def answer(self, text: str, reply_markup: Any = None) -> None:
        self.answers.append(text)


class _Backend:
    def __init__(self, answer: Any) -> None:
        self._answer = answer

    def _reply(self, method: str, path: str) -> Any:
        if isinstance(self._answer, Exception):
            raise self._answer
        return check_response(method, path, self._answer)

    async def get_usage(self, telegram_user_id: int) -> Any:
        assert telegram_user_id == USER_ID
        return self._reply("GET", "/api/v1/usage")

    async def run_checks(self, telegram_user_id: int) -> Any:
        assert telegram_user_id == USER_ID
        return self._reply("POST", "/api/v1/checks")

    async def get_lyrics_coverage(self) -> Any:
        return self._reply("GET", "/api/v1/reports/lyrics-coverage")


async def _ask(handler: Any, answer: Any) -> str:
    message = _Message()
    await handler(message, _Backend(answer))
    (text,) = message.answers
    return text


async def test_a_person_sees_their_own_use() -> None:
    assert await _ask(on_cost, {"own": OWN, "server": None}) == (
        "💸 <b>Language model</b>\n\n"
        "Today: $0.004 · Tokens: 1,000 · Calls: 1\n"
        "This week: $0.02 · Tokens: 3,000 · Calls: 2\n"
        "This month: $1.50 · Tokens: 20,000 · Calls: 9"
    )


async def test_an_administrator_sees_everybody_and_the_budget() -> None:
    month = OWN["month"]
    server = {
        **OWN,
        "budget_usd": 2.0,
        "spent_today_usd": 2.1,
        "paused": True,
        "people": [
            {"telegram_user_id": 1, "name": "Ann", "use": month},
            {"telegram_user_id": 2, "name": None, "use": month},
        ],
        "extensions": [{"name": "radar", "use": month}],
        "models": [],
    }
    text = await _ask(on_cost, {"own": OWN, "server": server})
    assert "⚠️ Budget for today: $2.10 of $2.00\nThe model's budget" in text
    assert "<b>By person this month</b>\nAnn: $1.50 · Tokens: 20,000\n?: " in text
    assert "<b>By module this month</b>\nradar" in text
    assert "By model" not in text and "👤 you\nToday" in text

    # alone, the person's use is everybody's
    server["people"] = server["people"][:1]
    text = await _ask(on_cost, {"own": OWN, "server": server})
    assert "By person" not in text and text.count("Today:") == 1


async def test_without_prices_it_says_how_to_get_them() -> None:
    free = _use(3, 3000, None)
    text = await _ask(on_cost, {"own": _periods(free, free, free), "server": None})
    assert "$" not in text and "LLM_PRICE_INPUT" in text


async def test_the_checks_say_what_is_wrong() -> None:
    def row(name: str, state: str, **more: Any) -> dict[str, Any]:
        empty = {"label": None, "extension": None, "code": None, "params": {}}
        return {"name": name, "state": state, **empty, **more}

    items = [
        row("database", "ok"),
        row("navidrome", "failed", label="Navidrome", code="navidrome_no_login"),
        row("offsite", "off"),
        row("disk", "warning", code="disk_low"),
        row("new", "ok", extension="gone"),
    ]
    assert await _ask(on_doctor, {"problems": 2, "items": items}) == (
        "🩺 <b>Configuration check</b>\nProblems: 2\n\n"
        "✅ Database\n"
        "❌ Navidrome — No login is set: NAVIDROME_USER and NAVIDROME_PASSWORD\n"
        "➖ Copies outside this computer — off\n"
        "⚠️ Disk space — The disk is running full\n"
        "✅ new"
    )
    assert "Everything is configured" in await _ask(
        on_doctor, {"problems": 0, "items": items[:1]}
    )


async def test_only_administrators_get_the_checks() -> None:
    refusal = refused(403, "admin_only")
    assert await _ask(on_doctor, refusal) == render_backend_error(refusal)
    down = BackendError(None, "down")
    assert await _ask(on_coverage, down) == render_backend_error(down)


async def test_the_lyrics_of_the_library() -> None:
    coverage = {
        "tracks": 200,
        "synced": 150,
        "plain": 20,
        "instrumental": 10,
        "missing": 20,
        "translated": 120,
        "providers": [
            {"name": "lrclib", "label": "LRCLIB", "tracks": 90},
            {"name": "genius", "label": "Genius", "tracks": 10},
        ],
    }
    text = await _ask(on_coverage, coverage)
    assert "200 tracks\n\n📝 Synced: 150 · 75%\n📄 Unsynced: 20 · 10%" in text
    assert text.endswith(
        "<b>Where they came from</b>\nLRCLIB: 90 · 90%\nGenius: 10 · 10%"
    )
    empty = {**dict.fromkeys(coverage, 0), "providers": []}
    assert "no tracks" in await _ask(on_coverage, empty)


def test_an_estimate_is_round() -> None:
    estimate = {"calls": 1.2, "tokens": 1234.0, "cost_usd": 0.0061}
    assert msg_estimate(estimate, 10) == "About 12,300 tokens · $0.06"
    assert msg_estimate({**estimate, "tokens": 3, "cost_usd": None}, 1) == (
        "About 100 tokens"
    )
