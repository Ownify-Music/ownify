"""``LOG_FORMAT=json``: everything that happens, one JSON object a line.

``audit.jsonl`` in the data folder gets the events of the journal and the lines
of the log, each with the request and the track it belongs to, for ``jq`` or a
log shipper. It is turned over at :data:`MAX_BYTES`; :data:`KEPT` older ones
stay beside it. The backups leave it out.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from app.config import Settings
from app.core.journal import add_reader, current_work

FILE_NAME = "audit.jsonl"
MAX_BYTES = 20 * 1024 * 1024
KEPT = 5
_EVENT = "ownify_event"


def is_audit_file(name: str) -> bool:
    """Whether a file of the data folder is this log or an older one."""
    return name == FILE_NAME or name.startswith(f"{FILE_NAME}.")


class _JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        moment = datetime.fromtimestamp(record.created, UTC)
        line: dict[str, Any] = {"time": moment.isoformat(timespec="milliseconds")}
        event = getattr(record, _EVENT, None)
        if event is None:
            line |= {
                "event": "log",
                "level": record.levelname.lower(),
                "logger": record.name,
                "message": record.getMessage(),
            }
            if record.exc_info:
                line["exception"] = self.formatException(record.exc_info)
        else:
            name, fields = event
            line |= {"event": name, **fields}
        work = current_work()
        for key in ("request_id", "track_id", "extension"):
            if (value := getattr(work, key)) is not None:
                line.setdefault(key, value)
        return json.dumps(line, ensure_ascii=False, default=str)


def audit_log(settings: Settings) -> Callable[[], None]:
    """Start the log if it is asked for; the answer stops it."""
    if settings.log_format != "json":
        return lambda: None
    return start_audit_log(settings.data_dir)


def start_audit_log(data_dir: str) -> Callable[[], None]:
    """Write from now on; the answer stops it."""
    handler = RotatingFileHandler(
        Path(data_dir) / FILE_NAME,
        maxBytes=MAX_BYTES,
        backupCount=KEPT,
        encoding="utf-8",
        delay=True,
    )
    handler.setFormatter(_JsonLines())
    root = logging.getLogger()
    root.addHandler(handler)

    def write(event: str, fields: Mapping[str, Any]) -> None:
        entry = logging.LogRecord("journal", logging.INFO, "", 0, event, None, None)
        setattr(entry, _EVENT, (event, fields))
        handler.handle(entry)

    remove_reader = add_reader(write)

    def stop() -> None:
        remove_reader()
        root.removeHandler(handler)
        handler.close()

    return stop
