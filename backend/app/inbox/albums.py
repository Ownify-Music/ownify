"""Read a folder of files into the albums and single tracks they are.

A value comes from the first place that has a usable one: the file's tag, its
name, the name of its folder. What nothing names stays ``unknown`` unless the
recording is recognised by its sound (:mod:`app.inbox.recognition`).
"""

from __future__ import annotations

import logging
import os
import stat
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

from app.inbox.file_names import (
    FolderGuess,
    NameGuess,
    disc_of_folder,
    is_generic,
    is_only_a_disc,
    read_file_name,
    read_folder_name,
    starts_with_number,
)
from app.inbox.spelling import usable
from app.library.audio_files import AUDIO_SUFFIXES, is_instrumental
from app.library.file_tags import FileTags, most_common, read_file_tags
from app.library.names import fold, names_match
from app.pipeline.audio_format import AudioFormat

logger = logging.getLogger(__name__)

VARIOUS_ARTISTS = "Various Artists"


@dataclass(frozen=True)
class FoundFile:
    """An audio file of the inbox (by its extension)."""

    path: Path
    size: int
    modified_ns: int
    # when anything about it changed last, in seconds
    changed: float


@dataclass
class FoundFolder:
    """The files of one folder and of its disc folders."""

    path: Path
    files: list[FoundFile] = field(default_factory=list)

    @property
    def changed(self) -> float:
        return max(file.changed for file in self.files)


@dataclass(frozen=True)
class IncomingTrack:
    """One file and what it is."""

    path: Path
    format: AudioFormat
    title: str | None = None
    artist: str | None = None
    album_artist: str | None = None
    album: str | None = None
    track_number: int | None = None
    disc_number: int | None = None
    duration: int = 0
    isrc: str | None = None

    @property
    def is_known(self) -> bool:
        return bool(self.title and (self.artist or self.album_artist))


@dataclass(frozen=True)
class IncomingAlbum:
    """Tracks that belong together; without ``album`` it is one single track."""

    folder: Path
    artist: str
    album: str | None
    tracks: tuple[IncomingTrack, ...]

    @property
    def multi_disc(self) -> bool:
        return any((track.disc_number or 1) > 1 for track in self.tracks)


@dataclass
class Reading:
    """What the files of a folder are."""

    albums: list[IncomingAlbum] = field(default_factory=list)
    unknown: list[IncomingTrack] = field(default_factory=list)
    unreadable: list[Path] = field(default_factory=list)


# ─── Finding the files ────────────────────────────────────────────────────────


def find_folders(root: Path) -> Iterator[FoundFolder]:
    """The folders below ``root`` that have audio, disc folders within theirs.

    Blocking. Hidden files and folders and links are left out.
    """
    found: dict[Path, FoundFolder] = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(name for name in dirs if not name.startswith("."))
        here = Path(folder)
        files = [file for name in sorted(names) if (file := _audio_file(here / name))]
        if not files:
            continue
        album = here
        if here != root and is_only_a_disc(here.name) and here.parent != root:
            album = here.parent
        found.setdefault(album, FoundFolder(album)).files.extend(files)
    yield from found.values()


def _audio_file(path: Path) -> FoundFile | None:
    if path.name.startswith(".") or path.suffix.lower() not in AUDIO_SUFFIXES:
        return None
    try:
        info = path.lstat()
        # neither a link nor a pipe
        if not stat.S_ISREG(info.st_mode) or is_instrumental(path):
            return None
    except OSError as error:
        logger.warning("inbox: %s cannot be read: %s", path, error)
        return None
    # a copy that keeps the old modification time still changes the other one
    changed = max(info.st_mtime, info.st_ctime)
    return FoundFile(path, info.st_size, info.st_mtime_ns, changed)


# ─── Reading them ─────────────────────────────────────────────────────────────


def read_folder(folder: FoundFolder, root: Path) -> Reading:
    """What the files of ``folder`` are, by tags and names (blocking)."""
    reading = Reading()
    tags: list[FileTags] = []
    for file in folder.files:
        found = read_file_tags(str(file.path))
        if found is None:
            reading.unreadable.append(file.path)
        else:
            tags.append(found)
    tracks = _with_names(tags, folder.path, root)
    reading.unknown = [track for track in tracks if not track.is_known]
    reading.albums = group(folder.path, [t for t in tracks if t.is_known])
    return reading


def _with_names(tags: list[FileTags], folder: Path, root: Path) -> list[IncomingTrack]:
    """The files with what their names add to their tags."""
    stems = [Path(item.path).stem for item in tags]
    numbered = sum(map(starts_with_number, stems)) > len(stems) / 2
    names = [read_file_name(stem, numbered=numbered) for stem in stems]
    about = _about_folder(folder, root)
    # "Artist - Title" is the way of the folder, not one song with a dash
    dashed = sum(len(name.parts) > 1 for name in names) > len(names) / 2
    tracks = [
        _track(item, name, about, dashed)
        for item, name in zip(tags, names, strict=True)
    ]
    return _with_folder(tracks, names, about)


def _about_folder(folder: Path, root: Path) -> FolderGuess:
    """What the folder's name says, with the artist of the folder above it."""
    if folder == root:
        return FolderGuess()
    about = read_folder_name(folder.name)
    parent = folder.parent
    if about.artist is None and parent != root and not is_generic(parent.name):
        above = read_folder_name(parent.name)
        if above.album and not above.artist:
            return replace(about, artist=above.album, deliberate=True)
    return about


def _track(
    tags: FileTags, name: NameGuess, about: FolderGuess, dashed: bool
) -> IncomingTrack:
    path = Path(tags.path)
    artist = usable(tags.artist)
    title = usable(tags.title, title=True)
    if title is None or artist is None:
        guessed_artist, guessed_title = _split(name, about, dashed)
        title = title or guessed_title
        artist = artist or guessed_artist
    return IncomingTrack(
        path=path,
        format=tags.format,
        title=title,
        artist=artist,
        album_artist=usable(tags.album_artist),
        album=usable(tags.album, title=True),
        track_number=tags.track_number or name.track_number,
        disc_number=tags.disc_number
        or name.disc_number
        or disc_of_folder(path.parent.name),
        duration=tags.duration or 0,
        isrc=tags.isrc,
    )


def _split(
    name: NameGuess, about: FolderGuess, dashed: bool
) -> tuple[str | None, str | None]:
    """Artist and title of the parts of a file name."""
    parts = list(name.parts)
    if not parts:
        return None, None
    if len(parts) == 1:
        return None, usable(parts[0], title=True)
    is_artist = (
        about.artist is None
        or dashed
        or names_match(parts[0], about.artist, fuzzy=True)
    )
    if not is_artist:
        return None, usable(" - ".join(parts), title=True)
    rest = parts[1:]
    if len(rest) > 1 and about.album and names_match(rest[0], about.album):
        rest = rest[1:]
    return usable(parts[0]), usable(" - ".join(rest), title=True)


def _with_folder(
    tracks: list[IncomingTrack], names: list[NameGuess], about: FolderGuess
) -> list[IncomingTrack]:
    """Artist and album of the folder where neither tag nor name has them.

    A folder without a year or an artist in its name may just hold a heap of
    songs: its name is an album only for numbered files or for several of one
    artist.
    """
    artists = Counter(fold(track.artist) for track in tracks if track.artist)
    together = (
        about.deliberate or not artists or (len(artists) == 1 and artists.total() > 1)
    )
    done = []
    for track, name in zip(tracks, names, strict=True):
        album = track.album
        if album is None and about.album and (together or name.track_number):
            album = about.album
        artist = track.artist or track.album_artist or about.artist
        done.append(replace(track, album=album, artist=artist))
    return done


# ─── Grouping ─────────────────────────────────────────────────────────────────


def group(folder: Path, tracks: Iterable[IncomingTrack]) -> list[IncomingAlbum]:
    """The albums of known tracks; a track without an album is one of its own."""
    by_album: dict[tuple[str, str], list[IncomingTrack]] = defaultdict(list)
    singles: list[IncomingAlbum] = []
    for track in tracks:
        if track.album is None:
            artist = track.artist or track.album_artist or ""
            singles.append(IncomingAlbum(folder, artist, None, (track,)))
        else:
            by_album[(fold(track.album), fold(track.album_artist))].append(track)
    albums = []
    for members in _joined(by_album).values():
        album = most_common(track.album for track in members)
        if album is not None:
            ordered = sorted(members, key=_order)
            artist = _album_artist(members)
            albums.append(IncomingAlbum(folder, artist, album, tuple(ordered)))
    return albums + singles


def _joined(
    by_album: dict[tuple[str, str], list[IncomingTrack]],
) -> dict[tuple[str, str], list[IncomingTrack]]:
    """Files without an album artist join the album that has one."""
    for (album, artist), members in list(by_album.items()):
        if artist:
            continue
        others = [key for key in by_album if key[0] == album and key[1]]
        if len(others) == 1:
            by_album[others[0]].extend(members)
            del by_album[(album, artist)]
    return by_album


def _album_artist(tracks: list[IncomingTrack]) -> str:
    named = most_common(track.album_artist for track in tracks)
    if named:
        return named
    counts = Counter(fold(track.artist) for track in tracks)
    key, count = counts.most_common(1)[0]
    # guests of a song or two do not make a compilation
    if count * 2 > len(tracks):
        main = most_common(t.artist for t in tracks if fold(t.artist) == key)
        return main or VARIOUS_ARTISTS
    shared = {_first_artist(track.artist or "") for track in tracks}
    if len(shared) == 1:
        return _without_guests(tracks[0].artist or "")
    return VARIOUS_ARTISTS


_GUESTS = (" feat. ", " feat ", " ft. ", " ft ", " featuring ", " & ", ", ", " и ")


def _without_guests(artist: str) -> str:
    lowered = artist.lower()
    cuts = [at for mark in _GUESTS if (at := lowered.find(mark)) > 0]
    return artist[: min(cuts)].strip() if cuts else artist


def _first_artist(artist: str) -> str:
    return fold(_without_guests(artist))


def _order(track: IncomingTrack) -> tuple[int, int, str]:
    return track.disc_number or 1, track.track_number or 999, track.path.name
