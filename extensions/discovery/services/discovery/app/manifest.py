"""What the container is and can do: the answer to ``GET /manifest``."""

from __future__ import annotations

from typing import Any

from app.texts import catalog

NAME = "discovery"
DISTANCES = ("close", "balanced", "far")
DEFAULT_DISTANCE = "balanced"
FEWEST_PICKS, MOST_PICKS, DEFAULT_PICKS = 3, 10, 5


def manifest() -> dict[str, Any]:
    texts = catalog()
    return {
        "protocol": 1,
        "name": NAME,
        "version": "1.0",
        "title": texts["title"],
        "needs": ["llm", "library"],
        "settings": [
            {
                "key": "distance",
                "type": "select",
                "label": texts["distance"],
                "default": DEFAULT_DISTANCE,
                "options": [{"value": d, "label": texts[d]} for d in DISTANCES],
            },
            {
                "key": "picks",
                "type": "number",
                "label": texts["picks"],
                "default": DEFAULT_PICKS,
                "min": FEWEST_PICKS,
                "max": MOST_PICKS,
            },
        ],
        "actions": [
            # without targets: only the module's page starts it
            {"id": "pick", "label": texts["pick"], "icon": "radar"},
            {
                "id": "similar",
                "label": texts["similar"],
                "targets": ["album", "track", "request"],
                "icon": "radar",
            },
            {"id": "preview", "label": texts["preview"], "icon": "headphones"},
        ],
    }
