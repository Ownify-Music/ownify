"""A notification is written in the language its envelope names."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.middlewares.locale import LocaleCache
from app.core.texts import current_locale
from app.extensions import BotRegistry
from app.internal_api.kinds import NotificationKind
from app.internal_api.server import create_internal_server


class _Bot:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send_message(self, chat_id: int, text: str, **_kwargs: Any) -> None:
        self.sent.append(text)


@pytest.mark.parametrize(
    ("envelope", "expected"),
    [({"locale": "ru"}, "ru"), ({"locale": "xx"}, "en"), ({}, "en")],
)
def test_the_envelope_names_the_language(
    envelope: dict[str, str], expected: str
) -> None:
    registry = BotRegistry()
    registry.begin("demo")
    registry.add_notification_handler(
        "demo_done", NotificationKind(render=lambda _payload: current_locale())
    )
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None, backend_internal_token="t", telegram_allowed_user_ids=[7]
    )
    bot, locales = _Bot(), LocaleCache()
    locales.store(7, "de", "en")
    app = create_internal_server(bot, settings, None, registry, locales)  # type: ignore[arg-type]
    body = {"type": "demo_done", "request_id": "r", "telegram_user_id": 7, **envelope}

    with TestClient(app) as client:
        response = client.post(
            "/internal/notify", json=body, headers={"X-Internal-Token": "t"}
        )

    assert response.status_code == 202
    assert bot.sent == [expected]
    assert locales.get(7, "de") == envelope.get("locale", "en")
