"""What an import did, or would do: for the Mini App, the command line and Telegram."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any

# the report names so many; the counts are of all
MAX_ALBUMS = 500
MAX_LEFT = 1000
# albums the message in Telegram names
SUMMARY_ALBUMS = 10


class Outcome(StrEnum):
    """What became of one file."""

    IMPORTED = "imported"
    REPLACED = "replaced"
    # the library has the same audio
    PRESENT = "present"
    # the library has another file of the same song
    CONFLICT = "conflict"
    # neither tags nor names nor its sound say what it is
    UNKNOWN = "unknown"
    # not an audio file, or a broken one
    UNREADABLE = "unreadable"
    # this format cannot take the place of another file
    NOT_REPLACED = "not_replaced"
    FAILED = "failed"


# an import somebody starts tries the others again
DONE = frozenset({Outcome.IMPORTED, Outcome.REPLACED, Outcome.PRESENT})
_NOT_LEFT = DONE


class State(StrEnum):
    RUNNING = "running"
    FINISHED = "finished"
    CANCELLED = "cancelled"
    DISK_FULL = "disk_full"
    FAILED = "failed"


@dataclass(frozen=True)
class AlbumLine:
    """An album in the report; ``target`` is its folder in the library."""

    artist_name: str
    # None: single tracks, ``title`` names one of them
    album_name: str | None
    title: str | None
    target: str
    tracks: int


@dataclass(frozen=True)
class LeftFile:
    """A file that was not imported; paths are relative to their folders."""

    path: str
    outcome: str
    # the file of the library that is in its place
    existing: str | None = None


@dataclass
class ImportReport:
    """One import; ``dry_run`` tells what would happen."""

    id: str
    folder: str
    strategy: str
    dry_run: bool
    started_at: float
    state: str = State.RUNNING
    finished_at: float | None = None
    # the folder that is worked on
    current: str | None = None
    files_total: int = 0
    files_done: int = 0
    # files that still change; the next import takes them
    settling: int = 0
    counts: dict[str, int] = field(default_factory=dict)
    albums_total: int = 0
    singles_total: int = 0
    # recordings could not be recognised by their sound: no answer, wrong keys
    recognition_failed: bool = False
    albums: list[AlbumLine] = field(default_factory=list)
    left: list[LeftFile] = field(default_factory=list)

    def count(self, outcome: str, number: int = 1) -> None:
        self.counts[outcome] = self.counts.get(outcome, 0) + number

    def add_left(self, path: str, outcome: str, existing: str | None = None) -> None:
        self.count(outcome)
        if outcome not in _NOT_LEFT and len(self.left) < MAX_LEFT:
            self.left.append(LeftFile(path, outcome, existing))

    def add_album(self, line: AlbumLine) -> None:
        if line.album_name is None:
            self.singles_total += 1
        else:
            self.albums_total += 1
        if len(self.albums) < MAX_ALBUMS:
            self.albums.append(line)

    @property
    def left_total(self) -> int:
        return sum(
            number
            for outcome, number in self.counts.items()
            if outcome not in _NOT_LEFT
        )

    @property
    def new_tracks(self) -> int:
        return self.counts.get(Outcome.IMPORTED, 0) + self.counts.get(
            Outcome.REPLACED, 0
        )

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "left_total": self.left_total}

    def summary(self) -> dict[str, Any]:
        """The payload of ``inbox_import_completed``."""
        named = [line for line in self.albums if line.album_name]
        return {
            "stopped": None if self.state == State.FINISHED else str(self.state),
            "albums": self.albums_total,
            "singles": self.singles_total,
            "tracks": self.new_tracks,
            "present": self.counts.get(Outcome.PRESENT, 0),
            "left": self.left_total,
            "names": [
                {"artist_name": line.artist_name, "album_name": line.album_name}
                for line in named[:SUMMARY_ALBUMS]
            ],
        }
