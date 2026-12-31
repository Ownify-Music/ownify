"""The bot's backend calls and renderers match the backend contract."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
import pytest
from tests.contract import (
    core_api,
    core_notification_types,
    mounted,
    operation,
    unknown_fields,
)

from app.core.backend_client import BackendClient
from app.internal_api import messages

pytestmark = pytest.mark.skipif(
    not mounted(), reason="contracts/ is not mounted at /app/contracts"
)

RID = "9b2f6c1e4a7d4f0e8c3b5a6d7e8f9012"

# Every BackendClient call with every optional argument set, so the request
# carries all the fields the bot can send.
CALLS: dict[str, Callable[[BackendClient], Awaitable[Any]]] = {
    "update_telegram_message": lambda c: c.update_telegram_message(RID, 2, 3),
    "get_request": lambda c: c.get_request(RID, telegram_user_id=1),
    "list_requests": lambda c: c.list_requests(1, limit=10, offset=0, query="kino"),
    "retry_request": lambda c: c.retry_request(
        RID, telegram_user_id=1, telegram_chat_id=2, telegram_message_id=3
    ),
    "retranslate_request": lambda c: c.retranslate_request(
        RID, telegram_user_id=1, force=True, target_language="de"
    ),
    "retry_lyrics": lambda c: c.retry_lyrics(
        RID, 3, telegram_user_id=1, replace_edited=True
    ),
    "get_lyrics_preview": lambda c: c.get_lyrics_preview(RID, 3, telegram_user_id=1),
    "get_settings": lambda c: c.get_settings(1),
    "update_settings": lambda c: c.update_settings(1, {"target_language": "de"}),
    "report_language": lambda c: c.report_language(1, "ru", name="Ann", username="ann"),
    "get_shared": lambda c: c.get_shared("al_x"),
    "request_shared": lambda c: c.request_shared("req_x", telegram_user_id=1),
    "get_access": lambda c: c.get_access(),
    "get_queue": lambda c: c.get_queue(1, 15),
    "get_server_settings": lambda c: c.get_server_settings(1),
    "update_server_settings": lambda c: c.update_server_settings(
        1, {"lyrics_mode": None}
    ),
    "report_bot": lambda c: c.report_bot("ownify_bot"),
    "create_invitation": lambda c: c.create_invitation(1),
    "create_device_code": lambda c: c.create_device_code(1),
    "get_devices": lambda c: c.get_devices(1),
    "end_device": lambda c: c.end_device("d1", 1),
    "revoke_invitation": lambda c: c.revoke_invitation(5, 1),
    "accept_invitation": lambda c: c.accept_invitation(
        "token", 1, name="Ann", username="ann"
    ),
    "start_library_scan": lambda c: c.start_library_scan(1),
    "get_usage": lambda c: c.get_usage(1),
    "run_checks": lambda c: c.run_checks(1),
    "get_lyrics_coverage": lambda c: c.get_lyrics_coverage(),
    "get_library_stats": lambda c: c.get_library_stats(),
    "preview_deletion": lambda c: c.preview_deletion(RID, 1),
    "trim_silence": lambda c: c.trim_silence(RID, 1),
    "leave_silence": lambda c: c.leave_silence(RID, 1),
    "delete_files": lambda c: c.delete_files(RID, 1),
    "clear_cache": lambda c: c.clear_cache("lyrics", 1),
    "list_remote_extensions": lambda c: c.list_remote_extensions(1),
    "update_remote_settings": lambda c: c.update_remote_settings(
        1, "demo", {"count": 7}
    ),
    "start_remote_action": lambda c: c.start_remote_action(
        1, "demo", "similar", {"kind": "request", "id": RID}
    ),
    "get_artist": lambda c: c.get_artist(1, name="AC/DC"),
}


async def _request_of(call: Callable[[BackendClient], Awaitable[Any]]) -> httpx.Request:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"users": [], "admins": [], "items": []})

    client = BackendClient("http://backend:8000", "secret")
    client._client = httpx.AsyncClient(
        base_url="http://backend:8000", transport=httpx.MockTransport(handler)
    )
    try:
        await call(client)
    finally:
        await client.aclose()
    return seen[0]


def _request_body_schema(op: dict[str, Any]) -> dict[str, Any] | None:
    body = op.get("requestBody")
    return body["content"]["application/json"]["schema"] if body else None


@pytest.mark.parametrize("name", sorted(CALLS))
async def test_backend_call_is_a_contracted_operation(name: str) -> None:
    request = await _request_of(CALLS[name])
    template, op = operation(request.method, request.url.path)

    declared = {p["name"] for p in op.get("parameters", []) if p["in"] == "query"}
    assert set(request.url.params) <= declared, f"{template}: undeclared query"
    schema = _request_body_schema(op)
    if request.content:
        assert schema is not None, f"{template} takes no body"
        problems = unknown_fields(json.loads(request.content), schema, template)
        assert problems == []


async def test_every_contracted_operation_is_called() -> None:
    called = set()
    for call in CALLS.values():
        request = await _request_of(call)
        template, _ = operation(request.method, request.url.path)
        called.add((request.method.lower(), template))

    contracted = {
        (method, path) for path, item in core_api()["paths"].items() for method in item
    }
    assert called == contracted


def test_the_core_delivers_every_core_notification_type() -> None:
    assert set(messages.notification_kinds()) == core_notification_types()


def test_a_fake_with_a_renamed_field_is_rejected() -> None:
    from tests.contract import check_response

    with pytest.raises(AssertionError, match="artist_name is not in the contract"):
        check_response(
            "PUT",
            f"/api/v1/requests/{RID}/telegram-message",
            {"status": "updated", "artist_name": "X"},
        )


def test_the_core_contract_has_no_module_field() -> None:
    schemas = core_api()["components"]["schemas"]

    assert "question" not in schemas["RequestDetailResponse"]["properties"]
