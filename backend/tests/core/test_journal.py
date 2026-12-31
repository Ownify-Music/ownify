"""Events reach their readers with the request and the track they belong to."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging

import httpx

from app.core import audit_log
from app.core.http_client import JournaledClient
from app.core.journal import add_reader, current_work, record, working_on
from app.core.task_manager import TaskManager

REQUEST = "a" * 32


def test_a_reader_gets_events_until_it_is_removed():
    seen = []
    remove = add_reader(lambda event, fields: seen.append((event, dict(fields))))
    record("status", status="queued", error=None)
    remove()
    record("status", status="done")
    assert seen == [("status", {"status": "queued"})]


def test_a_failing_reader_stops_neither_the_work_nor_the_others():
    seen = []

    def fail(event, fields):
        raise RuntimeError("full disk")

    removers = [add_reader(fail), add_reader(lambda event, _: seen.append(event))]
    try:
        record("status", status="queued")
    finally:
        for remove in removers:
            remove()
    assert seen == ["status"]


async def test_a_task_knows_its_request_and_threads_inherit_it():
    tasks, seen = TaskManager(), []

    async def work():
        with working_on(track_id=7):
            seen.append(await asyncio.to_thread(current_work))

    # started while another request is worked on
    with working_on(request_id="b" * 32):
        await tasks.spawn(f"lyrics:{REQUEST}", work())
        await tasks.spawn("audio:backfill", work())
        await asyncio.sleep(0.1)
    assert [(item.request_id, item.track_id) for item in seen] == [
        (REQUEST, 7),
        (None, 7),
    ]


async def test_calls_are_told_without_their_query():
    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/down":
            raise httpx.ConnectError("refused")
        return httpx.Response(404)

    seen = []
    remove = add_reader(lambda event, fields: seen.append((event, dict(fields))))
    try:
        async with JournaledClient(transport=httpx.MockTransport(answer)) as client:
            await client.get("http://music.example/rest/ping?p=secret")
            with contextlib.suppress(httpx.ConnectError):
                await client.get("http://music.example/down")
    finally:
        remove()
    assert [event for event, _ in seen] == ["http_call"] * 2
    first, second = (fields for _, fields in seen)
    assert first.pop("duration_ms") >= 0
    assert first == {
        "service": "music.example",
        "method": "GET",
        "path": "/rest/ping",
        "status": 404,
    }
    assert second["error"] == "ConnectError"


def test_the_audit_log_has_events_and_log_lines(tmp_path):
    stop = audit_log.start_audit_log(str(tmp_path))
    try:
        with working_on(request_id=REQUEST, track_id=3):
            record("file_written", what="lyrics", path="/data/music/Кино/1.lrc")
            logging.getLogger("app.test").warning("no lyrics for %s", "Кино")
    finally:
        stop()
    record("status", status="late")
    text = (tmp_path / audit_log.FILE_NAME).read_text(encoding="utf-8")
    event, line = (json.loads(row) for row in text.splitlines())
    assert "Кино" in text
    assert event.pop("time")
    assert event == {
        "event": "file_written",
        "what": "lyrics",
        "path": "/data/music/Кино/1.lrc",
        "request_id": REQUEST,
        "track_id": 3,
    }
    assert (line["event"], line["level"], line["track_id"]) == ("log", "warning", 3)
    assert line["message"] == "no lyrics for Кино"


def test_the_audit_log_is_turned_over(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_log, "MAX_BYTES", 500)
    stop = audit_log.start_audit_log(str(tmp_path))
    try:
        for _ in range(100):
            record("status", status="queued")
    finally:
        stop()
    names = sorted(path.name for path in tmp_path.iterdir())
    assert len(names) == audit_log.KEPT + 1
    assert all(audit_log.is_audit_file(name) for name in names)
