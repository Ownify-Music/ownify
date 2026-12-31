"""A language model that knows the words of the test songs (OpenAI's API).

A numbered list comes back numbered, anything else line by line; a line it
does not know becomes a Russian sentence, so the result is always Russian.
"""

from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Body, HTTPException
from stand_in.state import answer
from stand_in.words import TRANSLATION

router = APIRouter()
_NUMBERED = re.compile(r"^(\d+)([.)]\s*)(.*)$")


@router.post("/v1/chat/completions")
async def complete(payload: dict[str, Any] = Body()) -> dict[str, Any]:
    if status := answer("llm_status"):
        raise HTTPException(status)
    asked = payload["messages"][-1]["content"]
    text = "\n".join(_translate(line) for line in asked.splitlines())
    return {
        "choices": [{"message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": len(asked), "completion_tokens": len(text)},
    }


def _translate(line: str) -> str:
    if not line.strip():
        return line
    match = _NUMBERED.match(line)
    head, words = (match[1] + match[2], match[3]) if match else ("", line)
    return head + TRANSLATION.get(words.strip(), "Это ещё одна строка песни")
