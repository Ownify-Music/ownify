"""What the container is and can do: the answer to ``GET /manifest``."""

from __future__ import annotations

from typing import Any

from app.texts import catalog

NAME = "karaoke"
WORDS = "words"
INSTRUMENTAL = "instrumental"
ACTIONS = (WORDS, INSTRUMENTAL)
# a running or waiting job says that it is alive far more often
_TIMEOUT_SECONDS = 900


def manifest() -> dict[str, Any]:
    texts = catalog()
    return {
        "protocol": 1,
        "name": NAME,
        "version": "1.0",
        "title": texts["title"],
        "needs": ["lyrics", "files"],
        "actions": [
            {
                "id": action,
                "label": texts[action],
                "targets": ["track", "album", "request"],
                "icon": icon,
                "timeout_seconds": _TIMEOUT_SECONDS,
                "notify": True,
                "files": True,
            }
            for action, icon in ((WORDS, "mic"), (INSTRUMENTAL, "headphones"))
        ],
    }
