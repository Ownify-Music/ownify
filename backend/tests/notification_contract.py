"""Checks of notification payloads against ``contracts/notifications.json``
merged with the modules' fragments (``extensions/*/contracts/``).

The contract is mounted at ``/app/contracts`` by the test commands
and CI. :func:`check_payload` is called by the fake notifiers of the suite,
so every payload the application sends in a test is checked; without the
mount it does nothing (the dedicated contract tests skip instead).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
NOTIFICATIONS = CONTRACTS / "notifications.json"
# module folders; each may hold contracts/notifications.json (a fragment)
EXTENSIONS = Path(__file__).resolve().parents[1] / "extensions"

_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list, tuple),
    "object": (dict,),
    "null": (type(None),),
}


def mounted() -> bool:
    """Whether the contract files are available."""
    return NOTIFICATIONS.exists()


def merge_notifications(
    core: Mapping[str, Any], fragments: list[Mapping[str, Any]]
) -> dict[str, Any]:
    """Join the modules' fragments into the core notification types.

    A new type is added; for a type both declare, the properties and the
    required fields are joined.
    """
    merged = {name: dict(schema) for name, schema in core.items()}
    for fragment in fragments:
        for name, schema in fragment.items():
            if name not in merged:
                merged[name] = dict(schema)
                continue
            known = merged[name]
            known["properties"] = {**known["properties"], **schema["properties"]}
            known["required"] = [
                *known["required"],
                *(f for f in schema["required"] if f not in known["required"]),
            ]
    return merged


def fragment_files(name: str) -> list[Path]:
    """The modules' fragments of the contract file ``name``."""
    return sorted(EXTENSIONS.glob(f"*/contracts/{name}"))


@cache
def _schemas() -> dict[str, Any]:
    core = json.loads(NOTIFICATIONS.read_text(encoding="utf-8"))["notifications"]
    fragments = [
        json.loads(path.read_text(encoding="utf-8"))["notifications"]
        for path in fragment_files(NOTIFICATIONS.name)
    ]
    return merge_notifications(core, fragments)


def _type_ok(value: Any, declared: str | list[str]) -> bool:
    names = [declared] if isinstance(declared, str) else declared
    for name in names:
        if name == "integer" and isinstance(value, bool):
            continue
        if isinstance(value, _JSON_TYPES[name]):
            return True
    return False


def payload_problems(notification_type: str, payload: Mapping[str, Any]) -> list[str]:
    """What is wrong with ``payload`` for ``notification_type`` (empty = fine)."""
    schema = _schemas().get(notification_type)
    if schema is None:
        return [f"unknown notification type {notification_type!r}"]
    properties = schema["properties"]
    problems = [
        f"{notification_type}: missing field {name!r}"
        for name in schema["required"]
        if name not in payload
    ]
    for name, value in payload.items():
        if name not in properties:
            problems.append(
                f"{notification_type}: field {name!r} is not in the contract"
            )
        elif not _type_ok(value, properties[name]["type"]):
            problems.append(
                f"{notification_type}: field {name!r}={value!r} is not "
                f"{properties[name]['type']}"
            )
    return problems


def check_payload(notification_type: str, payload: Mapping[str, Any] | None) -> None:
    """Fail the test when a sent payload breaks the contract."""
    if not mounted():
        return
    problems = payload_problems(notification_type, payload or {})
    assert not problems, "; ".join(problems)
