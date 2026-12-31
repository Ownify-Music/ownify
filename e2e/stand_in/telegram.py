"""The Telegram Bot API: long polling, and a chat that keeps its messages.

The bot's calls are form-encoded; values that are objects are JSON inside.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import os
import time
from typing import Any
from urllib.parse import parse_qsl

from fastapi import APIRouter, Body, HTTPException, Request

router = APIRouter()
control = APIRouter()

_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
_BOT = {
    "id": int(_TOKEN.split(":")[0]),
    "is_bot": True,
    "first_name": "Ownify",
    "username": "ownify_e2e_bot",
    # what else getMe tells about a bot
    **dict.fromkeys(
        (
            "can_join_groups",
            "can_read_all_group_messages",
            "supports_inline_queries",
            "supports_guest_queries",
            "needs_inline_query_location",
            "can_connect_to_business",
            "has_main_web_app",
            "has_topics_enabled",
            "allows_users_to_create_topics",
            "has_topic_sidebar",
            "can_manage_bots",
            "supports_join_request_queries",
        ),
        False,
    ),
}

_update_ids = itertools.count(1)
_message_ids = itertools.count(1)
_updates: list[dict[str, Any]] = []
_arrived = asyncio.Event()
# (chat, message) -> the message as the chat shows it, with every text it had
_messages: dict[tuple[int, int], dict[str, Any]] = {}
_alerts: list[dict[str, Any]] = []
# commands, descriptions, menu buttons: method name without get/set -> value
_profile: dict[str, Any] = {}


@router.api_route("/bot{token}/{method}", methods=["GET", "POST"])
async def call(token: str, method: str, request: Request) -> dict[str, Any]:
    if token != _TOKEN:
        raise HTTPException(401)
    form = dict(parse_qsl((await request.body()).decode(), keep_blank_values=True))
    values = {**request.query_params, **{key: _value(form[key]) for key in form}}
    return {"ok": True, "result": await _result(method, values)}


def _value(raw: str) -> Any:
    """Objects and numbers are JSON; anything else is a text."""
    if raw[:1] in ("{", "["):
        return json.loads(raw)
    return raw


async def _result(method: str, values: dict[str, Any]) -> Any:
    match method:
        case "getMe":
            return _BOT
        case "getUpdates":
            return await _next_updates(int(values.get("offset") or 0))
        case "sendMessage":
            return _send(values)
        case "editMessageText" | "editMessageReplyMarkup":
            return _edit(values)
        case "deleteMessage":
            _messages.pop(_key(values), None)
            return True
        case "answerCallbackQuery":
            _alerts.append(values)
            return True
    return _profile_call(method, values)


def _profile_call(method: str, values: dict[str, Any]) -> Any:
    """What the bot writes about itself, per language and chat."""
    where = f"{values.pop('language_code', '')}/{values.pop('chat_id', '')}"
    if method.startswith("set"):
        value = next(iter(values.values()), None)
        _profile[f"{method[3:]}/{where}"] = value
        return True
    if method.startswith("get"):
        stored = _profile.get(f"{method[3:]}/{where}")
        match method:
            case "getMyCommands":
                return stored or []
            case "getMyDescription":
                return {"description": stored or ""}
            case "getMyShortDescription":
                return {"short_description": stored or ""}
            case "getChatMenuButton":
                return stored or {"type": "default"}
    return True


async def _next_updates(offset: int) -> list[dict[str, Any]]:
    _updates[:] = [item for item in _updates if item["update_id"] >= offset]
    if not _updates:
        _arrived.clear()
        try:
            await asyncio.wait_for(_arrived.wait(), 5)
        except TimeoutError:
            return []
    return list(_updates)


def _key(values: dict[str, Any]) -> tuple[int, int]:
    return int(values["chat_id"]), int(values["message_id"])


def _send(values: dict[str, Any]) -> dict[str, Any]:
    chat, number = int(values["chat_id"]), next(_message_ids)
    message = {
        "chat_id": chat,
        "message_id": number,
        "text": values.get("text", ""),
        "buttons": _buttons(values.get("reply_markup")),
        "texts": [values.get("text", "")],
    }
    _messages[chat, number] = message
    return _as_telegram(message)


def _edit(values: dict[str, Any]) -> dict[str, Any]:
    message = _messages.get(_key(values))
    if message is None:
        raise HTTPException(400, "message to edit not found")
    if "text" in values:
        message["text"] = values["text"]
        message["texts"].append(values["text"])
    message["buttons"] = _buttons(values.get("reply_markup"))
    return _as_telegram(message)


def _buttons(markup: Any) -> list[dict[str, Any]]:
    rows = (markup or {}).get("inline_keyboard") or []
    return [button for row in rows for button in row]


def _as_telegram(message: dict[str, Any]) -> dict[str, Any]:
    return {
        "message_id": message["message_id"],
        "date": int(time.time()),
        "chat": {"id": message["chat_id"], "type": "private"},
        "from": _BOT,
        "text": message["text"] or "…",
    }


# ─── For the driver: what a person does and sees ──────────────────────────────


def _arrive(update: dict[str, Any]) -> None:
    _updates.append({"update_id": next(_update_ids), **update})
    _arrived.set()


def _person(user_id: int, language: str) -> dict[str, Any]:
    return {
        "id": user_id,
        "is_bot": False,
        "first_name": "Person",
        "language_code": language,
    }


@control.post("/say")
async def say(
    user_id: int = Body(), text: str = Body(), language: str = Body("en")
) -> None:
    message: dict[str, Any] = {
        "message_id": next(_message_ids),
        "date": int(time.time()),
        "chat": {"id": user_id, "type": "private"},
        "from": _person(user_id, language),
        "text": text,
    }
    if text.startswith("/"):
        length = len(text.split()[0])
        message["entities"] = [{"type": "bot_command", "offset": 0, "length": length}]
    _arrive({"message": message})


@control.post("/press")
async def press(
    user_id: int = Body(),
    message_id: int = Body(),
    data: str = Body(),
    language: str = Body("en"),
) -> None:
    message = _messages[user_id, message_id]
    _arrive(
        {
            "callback_query": {
                "id": str(next(_message_ids)),
                "from": _person(user_id, language),
                "chat_instance": "1",
                "data": data,
                "message": _as_telegram(message),
            }
        }
    )


@control.get("/chat/{user_id}")
async def chat(user_id: int) -> list[dict[str, Any]]:
    """The bot's messages in the chat, oldest first."""
    return [item for (chat_id, _), item in _messages.items() if chat_id == user_id]


@control.get("/alerts")
async def alerts() -> list[dict[str, Any]]:
    return _alerts


@control.get("/profile")
async def profile() -> dict[str, Any]:
    return _profile
