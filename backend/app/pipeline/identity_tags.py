"""The tags that say which song of which album a file is, across formats.

A player's server recognizes a song by them: a file that carries the same
ones keeps its play counts, stars and places in playlists, whatever its
format is. :func:`read_identity` gives them under one set of names (those of
Vorbis comments), :func:`write_identity` makes a FLAC or MP4 file carry
exactly them. Only metadata is touched.
"""

from __future__ import annotations

from collections.abc import Callable

import mutagen
from mutagen.easymp4 import EasyMP4, EasyMP4Tags
from mutagen.flac import FLAC
from mutagen.id3 import ID3
from mutagen.mp4 import MP4

Identity = dict[str, list[str]]

#: File types :func:`write_identity` can write.
WRITABLE_SUFFIXES = frozenset({".flac", ".m4a", ".mp4"})

# name → its other spellings in Vorbis comments
_VORBIS: dict[str, tuple[str, ...]] = {
    "title": (),
    "titlesort": (),
    "subtitle": (),
    "artist": (),
    "artistsort": (),
    "artists": (),
    "albumartist": ("album artist", "album_artist"),
    "albumartistsort": (),
    "albumartists": ("album_artists",),
    "album": (),
    "albumsort": (),
    "albumversion": ("version", "musicbrainz_albumcomment"),
    "discsubtitle": ("setsubtitle",),
    "compilation": (),
    "tracknumber": (),
    "tracktotal": ("totaltracks",),
    "discnumber": (),
    "disctotal": ("totaldiscs",),
    "date": ("year", "recordingdate"),
    "originaldate": ("originalyear",),
    "releasedate": ("release_date",),
    "musicbrainz_trackid": (),
    "musicbrainz_releasetrackid": (),
    "musicbrainz_albumid": (),
    "musicbrainz_releasegroupid": (),
    "musicbrainz_artistid": (),
    "musicbrainz_albumartistid": (),
}
# told only where the new file is silent
_FILLED = {"genre": ()}

# name → (ID3 frame, MP4 atom); a missing one is a free-form tag
_FRAMES: dict[str, tuple[str | None, str | None]] = {
    "title": ("TIT2", "\xa9nam"),
    "titlesort": ("TSOT", "sonm"),
    "subtitle": ("TIT3", None),
    "artist": ("TPE1", "\xa9ART"),
    "artistsort": ("TSOP", "soar"),
    "albumartist": ("TPE2", "aART"),
    "albumartistsort": ("TSO2", "soaa"),
    "album": ("TALB", "\xa9alb"),
    "albumsort": ("TSOA", "soal"),
    "discsubtitle": ("TSST", None),
    "date": ("TDRC", "\xa9day"),
    "originaldate": ("TDOR", None),
    "releasedate": ("TDRL", None),
    "genre": ("TCON", "\xa9gen"),
}
# names of the free-form tags, compared without case
_FREE: dict[str, tuple[str, ...]] = {
    "subtitle": ("SUBTITLE",),
    "artists": ("ARTISTS",),
    "albumartists": ("ALBUMARTISTS", "ALBUM ARTISTS"),
    "albumversion": ("ALBUMVERSION", "VERSION", "MusicBrainz Album Comment"),
    "discsubtitle": ("DISCSUBTITLE",),
    "originaldate": ("ORIGINALDATE", "ORIGINALYEAR"),
    "releasedate": ("RELEASEDATE",),
    "musicbrainz_trackid": ("MusicBrainz Track Id",),
    "musicbrainz_releasetrackid": ("MusicBrainz Release Track Id",),
    "musicbrainz_albumid": ("MusicBrainz Album Id",),
    "musicbrainz_releasegroupid": ("MusicBrainz Release Group Id",),
    "musicbrainz_artistid": ("MusicBrainz Artist Id",),
    "musicbrainz_albumartistid": ("MusicBrainz Album Artist Id",),
}
_MB_OWNER = "http://musicbrainz.org"
_FREE_ATOM = "----:"
_TRUE = ("1", "true")

# mutagen's easy interface knows whose free-form tags players read
for _name, _keys in _FREE.items():
    if _name not in EasyMP4Tags.Set:
        EasyMP4Tags.RegisterFreeformKey(_name, _keys[0])


def read_identity(path: str) -> Identity:
    """The identity tags (and the genre) of an audio file; blank ones left out.

    Blocking.

    Raises:
        mutagen.MutagenError, OSError: the file cannot be read.
    """
    audio = mutagen.File(path)
    tags = audio.tags if audio is not None else None
    if tags is None:
        return {}
    if isinstance(tags, ID3):
        read = _from_id3(tags)
    elif isinstance(audio, MP4):
        read = _from_mp4(audio)
    elif hasattr(tags, "vendor"):
        read = _from_vorbis(tags)
    else:
        return {}
    found = {name: _clean(read(name)) for name in (*_VORBIS, *_FILLED)}
    return {name: values for name, values in found.items() if values}


def write_identity(path: str, identity: Identity) -> None:
    """Replace the file's identity tags with ``identity``; genres only fill a gap.

    Blocking.

    Raises:
        ValueError: neither a FLAC nor an MP4 file.
        mutagen.MutagenError, OSError: the file cannot be written.
    """
    audio = mutagen.File(path)
    if not isinstance(audio, (FLAC, MP4)):
        raise ValueError("only FLAC and MP4 files can take another file's place")
    if audio.tags is None:
        audio.add_tags()
    if isinstance(audio, FLAC):
        _to_flac(audio, identity)
        audio.save()
    else:
        _to_mp4(audio, identity)
        audio.save()
        _write_free_tags(path, identity)


def _clean(values: list[str]) -> list[str]:
    return [value.strip() for value in values if value.strip()]


def _numbers(value: str) -> tuple[str, str]:
    """``"3/12"`` as ``("3", "12")``; an unknown half is empty."""
    number, _, total = value.partition("/")
    return number.strip(), total.strip()


Reader = Callable[[str], list[str]]

# number tag → (ID3 frame, MP4 atom, which half)
_NUMBERS = {
    "tracknumber": ("TRCK", "trkn", 0),
    "tracktotal": ("TRCK", "trkn", 1),
    "discnumber": ("TPOS", "disk", 0),
    "disctotal": ("TPOS", "disk", 1),
}


def _from_vorbis(tags: object) -> Reader:
    def read(name: str) -> list[str]:
        for key in (name, *_VORBIS.get(name, ())):
            values = [str(value) for value in tags.get(key, [])]  # type: ignore[attr-defined]
            if name in ("tracknumber", "discnumber"):
                values = [_numbers(value)[0] for value in values]
            if _clean(values):
                return values
        if name in ("tracktotal", "disctotal"):
            number = name.replace("total", "number")
            return [
                _numbers(str(value))[1]
                for value in tags.get(number, [])  # type: ignore[attr-defined]
            ]
        return []

    return read


def _from_id3(tags: ID3) -> Reader:
    free = {
        frame.desc.casefold(): [str(text) for text in frame.text]
        for frame in tags.getall("TXXX")
    }

    def texts(frame: str) -> list[str]:
        return [str(text) for found in tags.getall(frame) for text in found.text]

    def read(name: str) -> list[str]:
        if name in _NUMBERS:
            frame, _, half = _NUMBERS[name]
            return [_numbers(text)[half] for text in texts(frame)[:1]]
        if name == "compilation":
            return texts("TCMP")
        if name == "genre":
            return [genre for found in tags.getall("TCON") for genre in found.genres]
        if name == "musicbrainz_trackid":
            for owner in tags.getall("UFID"):
                if owner.owner == _MB_OWNER:
                    return [owner.data.decode("ascii", "ignore")]
        frame_name = _FRAMES.get(name, (None, None))[0]
        values = texts(frame_name) if frame_name else []
        return values or _first_free(free, name)

    return read


def _from_mp4(audio: MP4) -> Reader:
    free = {
        _free_name(key): [bytes(value).decode("utf-8", "ignore") for value in values]
        for key, values in audio.tags.items()
        if key.startswith(_FREE_ATOM)
    }

    def read(name: str) -> list[str]:
        if name in _NUMBERS:
            _, atom, half = _NUMBERS[name]
            return [str(pair[half] or "") for pair in audio.get(atom, [])[:1]]
        if name == "compilation":
            return ["1"] if audio.get("cpil") else []
        atom_name = _FRAMES.get(name, (None, None))[1]
        values = [str(value) for value in audio.get(atom_name, [])] if atom_name else []
        return values or _first_free(free, name)

    return read


def _free_name(key: str) -> str:
    """The name in ``----:<whose>:<name>``, for comparing."""
    return key.rsplit(":", 1)[-1].casefold()


def _first_free(free: dict[str, list[str]], name: str) -> list[str]:
    for key in _FREE.get(name, ()):
        if _clean(free.get(key.casefold(), [])):
            return free[key.casefold()]
    return []


def _to_flac(audio: FLAC, identity: Identity) -> None:
    for name, others in _VORBIS.items():
        for key in (name, *others):
            audio.pop(key, None)
        if name in identity:
            audio[name] = identity[name]
    for name in _FILLED:
        if name in identity and not _clean(audio.get(name, [])):
            audio[name] = identity[name]


def _to_mp4(audio: MP4, identity: Identity) -> None:
    known = {key.casefold() for keys in _FREE.values() for key in keys}
    for key in list(audio.keys()):
        if key.startswith(_FREE_ATOM) and _free_name(key) in known:
            del audio[key]
    for name in _VORBIS:
        atom = _FRAMES.get(name, (None, None))[1]
        if atom is not None:
            audio.pop(atom, None)
            if name in identity:
                audio[atom] = identity[name]
    _set_mp4_numbers(audio, identity)
    if "genre" in identity and not _clean([str(g) for g in audio.get("\xa9gen", [])]):
        audio["\xa9gen"] = identity["genre"]


def _write_free_tags(path: str, identity: Identity) -> None:
    """The tags MP4 files have no atom of their own for."""
    found = {
        name: identity[name]
        for name in _FREE
        if name in identity and _FRAMES.get(name, (None, None))[1] is None
    }
    if found:
        audio = EasyMP4(path)
        audio.update(found)
        audio.save()


def _set_mp4_numbers(audio: MP4, identity: Identity) -> None:
    for number, total, atom in (
        ("tracknumber", "tracktotal", "trkn"),
        ("discnumber", "disctotal", "disk"),
    ):
        audio.pop(atom, None)
        pair = (_whole(identity.get(number)), _whole(identity.get(total)))
        if pair[0]:
            audio[atom] = [pair]
    audio.pop("cpil", None)
    if identity.get("compilation", [""])[0].lower() in _TRUE:
        audio["cpil"] = True


def _whole(values: list[str] | None) -> int:
    text = values[0] if values else ""
    return int(text) if text.isdecimal() else 0
