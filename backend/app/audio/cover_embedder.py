"""Put the cover of an album's folder into its audio files.

Players that read only the file show no picture for an album whose cover is
a ``cover.jpg`` beside it. :class:`CoverEmbedder` writes that picture into
each track that has none (FLAC, Ogg Vorbis/Opus, MP3, MP4). Metadata only:
the audio stream is never touched, and a picture already in the file is
never replaced.
"""

from __future__ import annotations

import base64
import logging
import re
from collections.abc import Callable
from pathlib import Path

from mutagen.flac import FLAC, Picture
from mutagen.id3 import APIC, ID3, ID3NoHeaderError
from mutagen.mp4 import MP4, MP4Cover
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis

from app.config import Settings
from app.pipeline.file_tags_writer import writable

logger = logging.getLogger(__name__)

EMBED_IMPORTED = "imported"
EMBED_ALL = "all"
LIBRARY_SOURCE = "library"

_STEMS = ("cover", "folder", "front")
_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})
_MAX_BYTES = 2 * 1024 * 1024
_DISC_FOLDER = re.compile(r"^(?:cd|disc|disk|диск)[\s._-]*\d+", re.IGNORECASE)
_FRONT = 3
_OGG_PICTURE = "metadata_block_picture"


def image_type(data: bytes) -> str | None:
    """``image/jpeg`` or ``image/png`` by content, ``None`` for anything else."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def folder_cover(folder: Path) -> Path | None:
    """The cover of an album folder; of the album for one of its disc folders."""
    found = _cover_in(folder)
    if found is None and _DISC_FOLDER.match(folder.name):
        found = _cover_in(folder.parent)
    return found


def _cover_in(folder: Path) -> Path | None:
    try:
        pictures = {
            entry.stem.lower(): entry
            for entry in sorted(folder.iterdir(), reverse=True)
            if entry.suffix.lower() in _SUFFIXES and entry.is_file()
        }
    except OSError:
        return None
    return next((pictures[stem] for stem in _STEMS if stem in pictures), None)


class CoverEmbedder:
    """Embed folder covers as ``COVER_EMBED`` says (sync; callers offload)."""

    def __init__(self, settings: Settings) -> None:
        self._mode = settings.cover_embed

    def applies_to(self, source_type: str | None) -> bool:
        """Whether the files of such a request get covers.

        ``imported`` leaves the albums a library scan registered alone: they
        are the owner's own files.
        """
        if self._mode == EMBED_ALL:
            return True
        return self._mode == EMBED_IMPORTED and source_type != LIBRARY_SOURCE

    def embed(self, path: str) -> bool:
        """Give the file its folder's cover; whether it was written.

        Never raises: a track without a picture still plays.
        """
        file = Path(path)
        write = _WRITERS.get(file.suffix.lower())
        if write is None:
            return False
        try:
            if _READERS[file.suffix.lower()](path):
                return False
            picture = self._picture(file.parent)
            if picture is None:
                return False
            with writable(path) as target:
                write(target, *picture)
            return True
        except Exception as error:  # noqa: BLE001 - a cover never fails a track
            logger.warning("cover not embedded into %s: %s", file.name, error)
            return False

    @staticmethod
    def _picture(folder: Path) -> tuple[bytes, str] | None:
        cover = folder_cover(folder)
        if cover is None:
            return None
        if cover.stat().st_size > _MAX_BYTES:
            logger.info("cover too large to embed: %s", cover)
            return None
        data = cover.read_bytes()
        mime = image_type(data)
        if mime is None:
            logger.info("not a JPEG or PNG cover: %s", cover)
            return None
        return data, mime


def embedded_picture(path: str) -> tuple[bytes, str] | None:
    """The first picture inside an audio file with its type (blocking)."""
    read = _READERS.get(Path(path).suffix.lower())
    data = read(path) if read is not None else None
    mime = image_type(data) if data else None
    return (data, mime) if data and mime else None


def write_picture(path: str, data: bytes, mime: str) -> None:
    """Put a front cover into an audio file that has none (blocking)."""
    _WRITERS[Path(path).suffix.lower()](path, data, mime)


def _ogg_reader(kind: type) -> Callable[[str], bytes | None]:
    def read(path: str) -> bytes | None:
        blocks = kind(path).get(_OGG_PICTURE)
        return Picture(base64.b64decode(blocks[0])).data if blocks else None

    return read


def _read_flac(path: str) -> bytes | None:
    pictures = FLAC(path).pictures
    return pictures[0].data if pictures else None


def _read_mp3(path: str) -> bytes | None:
    frames = load_id3(path).getall("APIC")
    return frames[0].data if frames else None


def _read_mp4(path: str) -> bytes | None:
    covers = MP4(path).get("covr")
    return bytes(covers[0]) if covers else None


def _flac_picture(data: bytes, mime: str) -> Picture:
    picture = Picture()
    picture.type = _FRONT
    picture.mime = mime
    picture.data = data
    return picture


def _write_flac(path: str, data: bytes, mime: str) -> None:
    audio = FLAC(path)
    audio.add_picture(_flac_picture(data, mime))
    audio.save()


def _ogg_writer(kind: type) -> Callable[[str, bytes, str], None]:
    def write(path: str, data: bytes, mime: str) -> None:
        audio = kind(path)
        if audio.tags is None:
            audio.add_tags()
        block = base64.b64encode(_flac_picture(data, mime).write()).decode("ascii")
        audio[_OGG_PICTURE] = [block]
        audio.save()

    return write


def load_id3(path: str) -> ID3:
    """The file's ID3v2 tag, or an empty one: an MP3 without any is valid."""
    try:
        return ID3(path)
    except ID3NoHeaderError:
        return ID3()


def _write_mp3(path: str, data: bytes, mime: str) -> None:
    tags = load_id3(path)
    tags.add(APIC(encoding=3, mime=mime, type=_FRONT, desc="", data=data))
    tags.save(path, v2_version=4)


def _write_mp4(path: str, data: bytes, mime: str) -> None:
    audio = MP4(path)
    if audio.tags is None:
        audio.add_tags()
    kind = MP4Cover.FORMAT_PNG if mime == "image/png" else MP4Cover.FORMAT_JPEG
    audio["covr"] = [MP4Cover(data, imageformat=kind)]
    audio.save()


_WRITERS: dict[str, Callable[[str, bytes, str], None]] = {
    ".flac": _write_flac,
    ".opus": _ogg_writer(OggOpus),
    ".ogg": _ogg_writer(OggVorbis),
    ".oga": _ogg_writer(OggVorbis),
    ".mp3": _write_mp3,
    ".m4a": _write_mp4,
    ".mp4": _write_mp4,
}
_READERS: dict[str, Callable[[str], bytes | None]] = {
    ".flac": _read_flac,
    ".opus": _ogg_reader(OggOpus),
    ".ogg": _ogg_reader(OggVorbis),
    ".oga": _ogg_reader(OggVorbis),
    ".mp3": _read_mp3,
    ".m4a": _read_mp4,
    ".mp4": _read_mp4,
}
