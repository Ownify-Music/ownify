"""What the stand-in was asked, and what the driver told it to answer."""

from __future__ import annotations

from typing import Any

# every call but those of the driver: {"part", "method", "path", "body"}
calls: list[dict[str, Any]] = []
# hosts somebody wanted to reach past the stand-in
strangers: list[str] = []
# set by the driver, read by the parts
answers: dict[str, Any] = {}


def answer(name: str, otherwise: Any = None) -> Any:
    """What the driver wants a part to say."""
    return answers.get(name, otherwise)
