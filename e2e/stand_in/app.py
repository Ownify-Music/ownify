"""The stand-in: one path prefix for every service it plays.

A module brings its own parts as the package ``module_parts`` with a
``PARTS`` mapping of prefix and router.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Body, FastAPI, Request, Response
from stand_in import llm, lyrics, music, state, telegram

PARTS = {"telegram": telegram.router, "llm": llm.router, "lyrics": lyrics.router}
_PROXY_PORT = 8001


async def _refuse(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """A proxy that lets nobody out: writes the wanted address down."""
    first = (await reader.readline()).decode("latin-1").split()
    if len(first) > 1:
        state.strangers.append(first[1])
    writer.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
    await writer.drain()
    writer.close()


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    async with await asyncio.start_server(_refuse, "0.0.0.0", _PROXY_PORT):
        yield


app = FastAPI(lifespan=_lifespan)


@app.middleware("http")
async def _write_down(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    part = request.url.path.split("/")[1]
    if part != "control":
        raw = await request.body()
        try:
            body: Any = json.loads(raw) if raw else None
        except ValueError:
            body = raw.decode("utf-8", "replace")
        state.calls.append(
            {
                "part": part,
                "method": request.method,
                "path": request.url.path.removeprefix(f"/{part}"),
                "query": dict(request.query_params),
                "body": body,
            }
        )
    return await call_next(request)


# ─── For the driver ───────────────────────────────────────────────────────────


@app.get("/control/health")
async def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/control/calls")
async def calls(part: str) -> list[dict[str, Any]]:
    return [call for call in state.calls if call["part"] == part]


@app.get("/control/strangers")
async def strangers() -> list[str]:
    return state.strangers


@app.put("/control/answers/{name}")
async def set_answer(name: str, value: Any = Body(embed=True)) -> None:
    state.answers[name] = value


app.include_router(music.router, prefix="/control/music")
app.include_router(telegram.control, prefix="/control/telegram")


def _with_module() -> dict[str, Any]:
    if importlib.util.find_spec("module_parts") is None:
        return PARTS
    import module_parts

    return {**PARTS, **module_parts.PARTS}


for _name, _router in _with_module().items():
    app.include_router(_router, prefix=f"/{_name}")
