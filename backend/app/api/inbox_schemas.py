"""Bodies of the import endpoints (:mod:`app.api.v1.inbox`)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Strategy = Literal["hardlink", "copy", "move"]
OnConflict = Literal["skip", "replace", "keep_both"]


class InboxImportOptions(BaseModel):
    """What an import does; what is left out comes from the settings."""

    # tell what would happen and change nothing
    dry_run: bool = False
    strategy: Strategy | None = None
    translate: bool | None = None
    on_conflict: OnConflict = "skip"
    # path of the file (relative to the folder) → what to do with it
    choices: dict[str, OnConflict] = Field(default_factory=dict, max_length=1000)
    # also files that were imported once
    again: bool = False


class InboxImportRequest(InboxImportOptions):
    """Body of ``POST /api/v1/library/import`` (the command line)."""

    # as the backend sees it; the inbox when left out
    folder: str | None = None
    # who owns the new requests; the first administrator when left out
    telegram_user_id: int | None = None
    # files that are brought at the same time
    workers: int = Field(default=4, ge=1, le=16)
    notify: bool = False


class InboxAlbumView(BaseModel):
    artist_name: str
    album_name: str | None
    title: str | None
    target: str
    tracks: int


class InboxLeftFile(BaseModel):
    path: str
    outcome: str
    existing: str | None


class InboxReportView(BaseModel):
    """An import that runs, or the latest one."""

    id: str
    folder: str
    strategy: str
    dry_run: bool
    state: str
    started_at: float
    finished_at: float | None
    current: str | None
    files_total: int
    files_done: int
    settling: int
    # outcome → number of files
    counts: dict[str, int]
    left_total: int
    albums_total: int
    singles_total: int
    albums: list[InboxAlbumView]
    left: list[InboxLeftFile]
    # AcoustID did not answer or refused the keys
    recognition_failed: bool


class FileManagerLink(BaseModel):
    """The way into the file manager: a path of this server, good for once."""

    path: str


class InboxStatus(BaseModel):
    """The import as it is, and what the next one would do by default."""

    running: bool
    folder: str
    strategy: Strategy
    translate: bool
    # recordings are recognised by their sound
    recognizes: bool
    # the file manager is there to put files into the folder
    files_enabled: bool
    report: InboxReportView | None
