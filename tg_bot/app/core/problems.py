"""Texts of the backend's problem codes.

A refusal, a failed request, a locked setting and an unavailable service name
a code; its text is ``problem-<code>`` of the core's catalogs or
``<module>-problem-<code>`` of a module's. The English message next to the
code is shown only when there is no text for it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.core.texts import Html, catalogs, t


def _text_id(code: str) -> str | None:
    known = catalogs()
    ids = [f"problem-{code}", *(f"{name}-problem-{code}" for name in known.modules)]
    return next((text_id for text_id in ids if known.has(text_id)), None)


def problem_text(
    code: Any, params: Mapping[str, Any] | None = None, detail: Any = None
) -> Html:
    """Why something did not work, as Telegram HTML in the current language."""
    text_id = _text_id(str(code)) if code else None
    if text_id is not None:
        return t(text_id, **(params or {}))
    return t("problem-unknown", detail=str(detail or code or "?"))
