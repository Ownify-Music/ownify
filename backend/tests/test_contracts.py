"""The bot ↔ backend contract files match the code."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from tests.notification_contract import mounted, payload_problems

from app.contracts import (
    CONTRACTS_DIR,
    documents,
    render,
)
from app.core.tg_notifier import TgNotifier
from app.extensions import ExtensionRegistry

pytestmark = pytest.mark.skipif(
    not mounted(), reason="contracts/ is not mounted at /app/contracts"
)

CARD = {"telegram_chat_id": 42, "telegram_message_id": 7}


def test_the_generated_documents_are_up_to_date() -> None:
    for path, document in documents(ExtensionRegistry()).items():
        committed = path.read_text(encoding="utf-8")

        assert path.parent == CONTRACTS_DIR
        assert render(document) == committed, (
            f"contracts/{path.name} is stale: run `python -m app.contracts` "
            "in the backend container and update the bot"
        )


async def _sent(call: Any) -> list[dict[str, Any]]:
    envelopes: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        envelopes.append(json.loads(request.content))
        return httpx.Response(200, json={"status": "queued"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    notifier = TgNotifier("http://tg_bot:8081", "t", http_client=client)
    await call(notifier)
    await client.aclose()
    return envelopes


NOTIFIER_CALLS = {
    "lyrics_started": lambda n: n.notify_lyrics_started(
        telegram_user_id=1,
        request_id="r",
        artist_name="A",
        album_name="B",
        total_tracks=10,
        **CARD,
    ),
    "lyrics_track_retried": lambda n: n.notify_lyrics_track_retried(
        telegram_user_id=1,
        request_id="r",
        artist_name="A",
        album_name="B",
        track_number=3,
        track_title="T",
        lyrics_status="translated",
        **CARD,
    ),
}


@pytest.mark.parametrize("notification_type", sorted(NOTIFIER_CALLS))
async def test_notifier_method_sends_a_contract_payload(notification_type: str) -> None:
    envelopes = await _sent(NOTIFIER_CALLS[notification_type])

    assert [e["type"] for e in envelopes] == [notification_type]
    assert payload_problems(notification_type, envelopes[0]["payload"]) == []


def test_the_core_contract_lists_the_core_notification_types() -> None:
    from tests.notification_contract import NOTIFICATIONS

    core = json.loads(NOTIFICATIONS.read_text(encoding="utf-8"))["notifications"]
    # sent through ``notify`` directly: the lyrics summary, failures, scans
    assert set(core) == set(NOTIFIER_CALLS) | {
        "lyrics_completed",
        "request_failed",
        "inbox_import_completed",
        "silence_found",
        "library_scan_completed",
        "library_scan_finished",
        "weekly_album",
        "disk_low",
        "device_signed_in",
        "device_codes_guessed",
        "llm_budget",
        "service_degraded",
        "service_recovered",
        "extension_job_finished",
        "night_summary",
    }


def test_fragments_add_types_and_join_the_fields_of_a_shared_type() -> None:
    from tests.notification_contract import merge_notifications

    core = {"done": {"properties": {"a": {}}, "required": ["a"]}}
    fragment = {
        "done": {"properties": {"b": {}}, "required": ["b"]},
        "started": {"properties": {}, "required": []},
    }

    merged = merge_notifications(core, [fragment])

    assert set(merged) == {"done", "started"}
    assert set(merged["done"]["properties"]) == {"a", "b"}
    assert merged["done"]["required"] == ["a", "b"]
    assert core["done"]["required"] == ["a"]


def test_a_renamed_field_breaks_the_contract() -> None:
    problems = payload_problems(
        "request_failed",
        {"artist": "A", "album_name": "B", "stage": "s", "error": "e", **CARD},
    )

    assert "request_failed: missing field 'artist_name'" in problems
    assert "request_failed: field 'artist' is not in the contract" in problems
