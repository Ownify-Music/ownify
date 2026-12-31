"""What a translation is expected to take, and the report about the lyrics."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from tests.access.test_people import _call
from tests.notification_contract import payload_problems
from tests.spending.test_ledger import ANN, _Server, factory  # noqa: F401 - fixture

from app.access.people import People
from app.core.journal import working_on
from app.lyrics.lyrics_notifications import LyricsNotifier, LyricsRun
from app.spending.estimate import Estimates, TrackEstimate


def _estimates(server: _Server) -> Estimates:
    return Estimates(server.settings, server.ledger, server.factory, lambda: server.now)


async def _translate(server: _Server, track: int, *calls: tuple[int, int]) -> None:
    with working_on(track_id=track, request_id="r1"):
        for prompt, completion in calls:
            await server.ledger.add("small", prompt, completion, 5)


async def test_a_typical_song_until_there_is_a_history(factory) -> None:  # noqa: F811
    server = _Server(factory, llm_model="small")
    typical = TrackEstimate(1.0, 2000, pytest.approx(0.0028))
    assert await _estimates(server).per_track() == typical
    for track in range(4):
        await _translate(server, track, (100, 100))
    assert await _estimates(server).per_track() == typical
    # the fifth is enough; it needed two calls
    await _translate(server, 5, (100, 100), (400, 100))
    assert await _estimates(server).per_track() == TrackEstimate(
        1.2, 300, pytest.approx((180 * 1 + 120 * 2) / 1e6)
    )


async def test_only_lately_and_with_the_same_model(factory) -> None:  # noqa: F811
    server = _Server(factory, llm_model="small", llm_price_input=None)
    for track in range(9):
        await _translate(server, track, (100, 100))
    # a module's calls belong to no track
    await server.ledger.add("small", 9000, 9000, 5)
    assert await _estimates(server).per_track() == TrackEstimate(1.0, 200, None)
    server.settings.llm_model = "large"
    assert (await _estimates(server).per_track()).tokens == 2000
    server.settings.llm_model = "small"
    server.now += timedelta(days=90)
    assert (await _estimates(server).per_track()).tokens == 2000


@pytest.mark.parametrize(
    ("enabled", "untranslated", "told"),
    [(True, 3, True), (True, 0, False), (False, 3, False)],
)
async def test_the_summary_tells_it_while_there_is_something_to_translate(
    factory,  # noqa: F811
    enabled: bool,
    untranslated: int,
    told: bool,
) -> None:
    server = _Server(factory, llm_model="small")
    sent: list[dict[str, Any]] = []

    async def notify(**message: Any) -> None:
        sent.append(message["payload"])

    notifier = LyricsNotifier(
        factory,
        SimpleNamespace(notify=notify),
        translation_enabled=enabled,
        estimate=_estimates(server).for_payload,
    )
    counts = dict.fromkeys(
        (
            "total_tracks",
            "translated_tracks",
            "low_quality_tracks",
            "synced_tracks",
            "plain_tracks",
            "instrumental_tracks",
            "not_found_tracks",
            "failed_tracks",
            "missing_tracks",
        ),
        0,
    )
    await notifier.completion(
        LyricsRun("r1", ANN, "A", "B", None, None, None, silent=False),
        "completed",
        {**counts, "untranslated_tracks": untranslated},
    )
    assert payload_problems("lyrics_completed", sent[0]) == []
    assert (sent[0]["estimate"] is not None) is told


async def test_the_routes(factory) -> None:  # noqa: F811
    server = _Server(factory, llm_model="small")
    people = People(server.settings, factory)

    async def coverage() -> dict[str, Any]:
        return {
            "tracks": 4,
            "synced": 1,
            "plain": 1,
            "instrumental": 0,
            "missing": 2,
            "translated": 1,
            "providers": [
                {"name": "lrclib", "tracks": 1},
                {"name": "radio", "tracks": 1},
            ],
        }

    state = {
        "estimates": _estimates(server),
        "library_statistics": SimpleNamespace(lyrics_coverage=coverage),
        "extensions": SimpleNamespace(
            lyrics_sources=[SimpleNamespace(labels={"radio": "Radio"}), object()]
        ),
    }
    for path in ("/tma/translation-estimate",):
        answer = await _call(people, "get", path, state=state)
        assert answer.json() == {"calls": 1.0, "tokens": 2000.0, "cost_usd": 0.0028}
    report = (
        await _call(people, "get", "/reports/lyrics-coverage", state=state)
    ).json()
    assert [share["label"] for share in report["providers"]] == ["LRCLIB", "Radio"]
