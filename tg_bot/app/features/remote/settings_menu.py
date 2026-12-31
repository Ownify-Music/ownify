"""The sub-menu of `/settings` a container's manifest describes."""

from collections.abc import Mapping
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.keyboards import rows_that_fit
from app.core.messages import esc
from app.core.remote_extensions import PREFIX, RESET, SET, Container, digest
from app.core.settings_kit import MENU, MENU_MAIN, current, setting_button
from app.core.texts import plain, t

ON, OFF = "✅", "⬜"

Field = Mapping[str, Any]


def menu_text(container: Container) -> str:
    """The title and every setting with its value."""
    lines = [f"🧩 <b>{esc(container['title'])}</b>", ""]
    lines += [f"{esc(f['label'])}: {esc(_shown(f))}" for f in container["settings"]]
    return "\n".join([*lines, "", t("remote-settings-text")])


def _shown(field: Field) -> str:
    if field["type"] == "boolean":
        return ON if field["value"] else OFF
    if field["type"] == "select":
        labels = {option["value"]: option["label"] for option in field["options"]}
        return str(labels.get(field["value"], field["value"]))
    return str(field["value"])


def menu_keyboard(container: Container) -> InlineKeyboardMarkup:
    """The values to choose from, `[ ↩️ Default ]` and `[ ‹ Back ]`."""
    rows = [_row(container["name"], field) for field in container["settings"]]
    reset = InlineKeyboardButton(
        text=plain("settings-default-button"),
        callback_data=f"{PREFIX}{RESET}:{digest(container['name'])}",
    )
    back = setting_button(plain("settings-back-button"), MENU, MENU_MAIN)
    return InlineKeyboardMarkup(inline_keyboard=rows_that_fit([*rows, [reset], [back]]))


def _row(name: str, field: Field) -> list[InlineKeyboardButton]:
    def button(text: str, value: str) -> InlineKeyboardButton:
        key = digest(name, field["key"])
        return InlineKeyboardButton(
            text=text, callback_data=f"{PREFIX}{SET}:{key}:{value}"
        )

    label, value = str(field["label"]), field["value"]
    if field["type"] == "boolean":
        return [button(f"{ON if value else OFF} {label}", str(int(not value)))]
    if field["type"] == "select":
        return [
            button(
                current(option["label"], option["value"] == value),
                digest(option["value"]),
            )
            for option in field["options"]
        ]
    step = field.get("step") or 1
    row = [button(f"{label}: {value}", str(value))]
    if value - step >= field["min"]:
        row.insert(0, button("−", str(value - step)))
    if value + step <= field["max"]:
        row.append(button("+", str(value + step)))
    return row


def find_container(containers: list[Container], token: str) -> Container | None:
    """The container a button of the menu names."""
    return next((c for c in containers if digest(c["name"]) == token), None)


def find_change(
    containers: list[Container], token: str, value: str
) -> tuple[Container, dict[str, Any]] | None:
    """The container and the change a value button asks for.

    ``None`` when the module no longer has the setting or the choice; whether
    a number is allowed is up to the backend.
    """
    for container in containers:
        for field in container["settings"]:
            if digest(container["name"], field["key"]) == token:
                chosen = _parsed(field, value)
                return None if chosen is None else (container, {field["key"]: chosen})
    return None


def _parsed(field: Field, value: str) -> bool | int | str | None:
    if field["type"] == "boolean":
        return {"0": False, "1": True}.get(value)
    if field["type"] == "select":
        offered = (option["value"] for option in field["options"])
        return next((item for item in offered if digest(item) == value), None)
    try:
        return int(value)
    except ValueError:
        return None
