"""The limits among the settings of the server: per person, and the budget."""

from collections.abc import Mapping
from typing import Any

from aiogram.types import InlineKeyboardMarkup

from app.core.callbacks import encode_server
from app.core.formatting import money
from app.core.formatting import number as format_number
from app.core.keyboards import paged_choices, rows_that_fit
from app.core.settings_kit import (
    DEFAULT,
    MENU,
    current,
    default_mark,
    server_back,
    server_button,
)
from app.core.texts import Html, plain, t

LIMITS_MENU = "limits"

#: short key → the backend's setting, the id of its name, the numbers offered
LIMITS: dict[str, tuple[str, str, tuple[int, ...]]] = {
    "req": (
        "user_max_requests_per_day",
        "limit-requests",
        (3, 5, 10, 20, 50, 100),
    ),
    "act": ("user_max_active_requests", "limit-active", (1, 2, 3, 5, 10, 20)),
    "tok": (
        "user_max_llm_tokens_per_day",
        "limit-tokens",
        (20_000, 50_000, 100_000, 200_000, 500_000, 1_000_000),
    ),
    "usd": ("llm_daily_budget_usd", "limit-budget", (1, 2, 5, 10, 20, 50)),
}
#: of everybody together, in dollars
BUDGET = "usd"


def _value(key: str, value: float) -> Html:
    """A limit as it is written; without one a word for that."""
    if not value:
        return t("limit-none")
    return Html(money(value) if key == BUDGET else format_number(int(value)))


def parse_limit(key: str, value: str) -> int | None:
    """The number of a tapped button; ``None`` when it is none of them."""
    number = int(value) if value.isdecimal() and len(value) < 10 else -1
    return number if number in (0, *LIMITS[key][2]) else None


def _text(key: str, value: int) -> str:
    """:func:`_value` for a button, which takes no markup."""
    return str(_value(key, value)) if value else plain("limit-none")


def limits_screen(settings: Mapping[str, Any]) -> tuple[str, InlineKeyboardMarkup]:
    """The limits, and a button to change each."""
    values = settings.get("values") or {}
    customized = settings.get("customized") or []
    lines = [t("server-limits-menu"), ""]
    rows = []
    for key, (setting, name, _numbers) in LIMITS.items():
        if key == BUDGET:
            lines += ["", t("server-budget-note")]
        value = _value(key, values.get(setting) or 0)
        line = t("server-limit-line", name=t(name), value=value)
        lines.append(line + ("" if setting in customized else default_mark()))
        rows.append([server_button(plain(name), MENU, key)])
    return "\n".join(lines), InlineKeyboardMarkup(
        inline_keyboard=[*rows, server_back()]
    )


def limit_screen(
    settings: Mapping[str, Any], key: str
) -> tuple[str, InlineKeyboardMarkup]:
    """The numbers one limit can have."""
    setting, name, numbers = LIMITS[key]
    chosen = (settings.get("values") or {}).get(setting) or 0
    buttons = [
        server_button(
            current(_text(key, number), number == chosen),
            key,
            str(number),
        )
        for number in (0, *numbers)
    ]
    rows = [
        *paged_choices(buttons, 1, lambda to: encode_server(MENU, key)),
        [server_button(plain("settings-default-button"), key, DEFAULT)],
        [server_button(plain("settings-back-button"), MENU, LIMITS_MENU)],
    ]
    return Html(f"🚦 <b>{t(name)}</b>"), InlineKeyboardMarkup(
        inline_keyboard=rows_that_fit(rows)
    )
