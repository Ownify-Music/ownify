"""How JSON columns are written."""

from __future__ import annotations

import json
from typing import Any


def store_json(value: Any) -> str:
    """Serialise a JSON column as readable UTF-8 (``Мещера``, not ``\\u041c...``)."""
    return json.dumps(value, ensure_ascii=False)
