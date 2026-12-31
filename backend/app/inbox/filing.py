"""One album of the inbox into the library.

:class:`Filer` decides for every file where it goes and what is there
already, brings the files, writes the names they lacked and registers the
album as a request, which the usual pipeline takes from there.
"""

from __future__ import annotations

import asyncio
import logging
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.db.statuses import STATUS_IMPORTING
from app.inbox import belongings, placing
from app.inbox.albums import IncomingAlbum, IncomingTrack
from app.inbox.placing import DiskFullError, OnConflict, Strategy
from app.inbox.report import Outcome
from app.inbox.spelling import usable
from app.library.scanner import SOURCE_TYPE
from app.pipeline.file_importer import ImportedTrack
from app.pipeline.file_replacer import ReplacementError, replace_track_file
from app.pipeline.identity_tags import WRITABLE_SUFFIXES
from app.pipeline.request_pipeline import RequestPipeline
from app.pipeline.track_tags import TrackTags, fill_missing_tags

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FilingOptions:
    """How files are filed; ``decisions`` are about single files (by path)."""

    strategy: Strategy = "hardlink"
    on_conflict: OnConflict = "skip"
    decisions: Mapping[Path, OnConflict] = field(default_factory=dict)
    translate: bool = False
    workers: int = 4


@dataclass
class Filing:
    """What becomes of one file."""

    track: IncomingTrack
    index: int
    target: Path
    outcome: Outcome
    existing: Path | None = None
    # the lyrics that came with it are in the library
    lyrics_taken: bool = False


@dataclass
class FiledAlbum:
    """An album after :meth:`Filer.file`, or as it is planned."""

    album: IncomingAlbum
    folder: Path
    filings: list[Filing]
    request_id: str | None = None
    # requests with a track whose file is another one now
    replaced_in: set[str] = field(default_factory=set)
    disk_full: bool = False


class Filer:
    """Brings albums into the library; the caller holds the scanner's lock."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        pipeline: RequestPipeline,
        music_dir: Path,
    ) -> None:
        self._session_factory = session_factory
        self._pipeline = pipeline
        self._music_dir = music_dir

    # ─── The plan ─────────────────────────────────────────────────────────────

    async def plan(self, album: IncomingAlbum, options: FilingOptions) -> FiledAlbum:
        """Where the files go and what is there already; changes nothing."""
        known: list[str] = []
        if album.album is not None:
            async with self._session_factory() as session:
                known = await repository.list_album_files(
                    session, album.artist, album.album
                )
        return await asyncio.to_thread(
            self._planned, album, options, [Path(path) for path in known]
        )

    def _planned(
        self, album: IncomingAlbum, options: FilingOptions, known: list[Path]
    ) -> FiledAlbum:
        folder = placing.folder_of(self._music_dir, album)
        filings: list[Filing] = []
        taken: dict[Path, Path] = {}
        for index, track in enumerate(album.tracks, start=1):
            target = placing.place_of(folder, album, track, index)
            existing = placing.find_existing(target, known)
            twin = placing.find_among(target, taken)
            choice = options.decisions.get(track.path, options.on_conflict)
            filing = Filing(track, index, target, Outcome.IMPORTED, existing or twin)
            if existing is not None or twin is not None:
                self._settle(filing, taken.get(twin) if twin else existing, choice)
            if filing.outcome is Outcome.IMPORTED:
                while filing.target in taken:
                    filing.target = placing.next_name(filing.target)
                taken[filing.target] = track.path
            filings.append(filing)
        return FiledAlbum(album, folder, filings)

    @staticmethod
    def _settle(filing: Filing, other: Path | None, choice: OnConflict) -> None:
        """Decide about a file whose song has one already."""
        source = filing.track.path
        if other is not None and placing.same_sound(source, other):
            filing.outcome = Outcome.PRESENT
        elif choice == "keep_both":
            filing.target = placing.free_name(filing.target)
        elif choice == "replace" and other == filing.existing:
            can = source.suffix.lower() in WRITABLE_SUFFIXES
            filing.outcome = Outcome.REPLACED if can else Outcome.NOT_REPLACED
        else:
            filing.outcome = Outcome.CONFLICT

    # ─── The work ─────────────────────────────────────────────────────────────

    async def file(
        self,
        album: IncomingAlbum,
        options: FilingOptions,
        *,
        telegram_user_id: int,
        parent_request_id: str,
        root: Path,
    ) -> FiledAlbum:
        """Bring the album's files into the library and register it."""
        filed = await self.plan(album, options)
        limit = asyncio.Semaphore(max(1, options.workers))

        async def one(filing: Filing) -> None:
            async with limit:
                await self._bring(filed, filing, options.strategy)

        await asyncio.gather(*(one(filing) for filing in filed.filings))
        brought = [f for f in filed.filings if f.outcome is Outcome.IMPORTED]
        if brought:
            await self._register(
                filed, brought, options, telegram_user_id, parent_request_id, root
            )
        if options.strategy == "move":
            await asyncio.to_thread(self._tidy, filed, root)
        return filed

    async def _bring(
        self, filed: FiledAlbum, filing: Filing, strategy: Strategy
    ) -> None:
        if filed.disk_full and filing.outcome in (Outcome.IMPORTED, Outcome.REPLACED):
            filing.outcome = Outcome.FAILED
            return
        try:
            if filing.outcome is Outcome.IMPORTED:
                await asyncio.to_thread(self._place, filed.album, filing, strategy)
            elif filing.outcome is Outcome.REPLACED and filing.existing is not None:
                await self._replace(filed, filing, filing.existing, strategy)
        except DiskFullError:
            filed.disk_full = True
            filing.outcome = Outcome.FAILED
        except (OSError, ReplacementError) as error:
            logger.warning("inbox: %s not imported: %s", filing.track.path, error)
            filing.outcome = Outcome.FAILED

    @staticmethod
    def _place(album: IncomingAlbum, filing: Filing, strategy: Strategy) -> None:
        track, target = filing.track, filing.target
        lyrics = belongings.read_lyrics(track.path)
        placing.put(track.path, target, strategy)
        names = TrackTags(
            title=track.title,
            artist=track.artist or album.artist,
            album_artist=album.artist,
            album=album.album,
            track_number=track.track_number,
            disc_number=track.disc_number,
        )
        # a broken name, a placeholder: not what a person wrote
        fill_missing_tags(str(target), names, is_wrong=_is_wrong)
        if lyrics:
            try:
                written = belongings.write_lyrics(lyrics, target)
                filing.lyrics_taken = written is not None
            except OSError as error:
                logger.warning("inbox: the lyrics of %s: %s", target, error)

    async def _replace(
        self, filed: FiledAlbum, filing: Filing, old: Path, strategy: Strategy
    ) -> None:
        source = filing.track.path
        with tempfile.TemporaryDirectory(
            prefix=".inbox-", dir=self._music_dir.parent
        ) as folder:
            # the replacer writes other tags into the file it gets
            copy = Path(folder) / source.name
            await asyncio.to_thread(placing.put, source, copy, "copy")
            done = await replace_track_file(
                self._session_factory, old, copy, self._music_dir
            )
        filing.target = done.path
        filed.replaced_in |= done.request_ids
        if strategy == "move" and await asyncio.to_thread(
            placing.same_sound, source, done.path
        ):
            await asyncio.to_thread(source.unlink)

    async def _register(
        self,
        filed: FiledAlbum,
        brought: list[Filing],
        options: FilingOptions,
        telegram_user_id: int,
        parent_request_id: str,
        root: Path,
    ) -> None:
        """Make the request of the album: silent, a part of the import."""
        album = filed.album
        if album.album is not None:
            try:
                sources = [track.path for track in album.tracks]
                targets = [filing.target for filing in brought]
                await asyncio.to_thread(
                    belongings.bring_cover, [*sources, *targets], filed.folder
                )
            except OSError as error:
                logger.warning("inbox: the cover of %s: %s", filed.folder, error)
        tracks = [
            ImportedTrack(
                file_path=str(filing.target),
                title=filing.track.title or filing.target.stem,
                track_number=filing.track.track_number or filing.index,
                duration=filing.track.duration,
                disc_number=filing.track.disc_number,
                format=filing.track.format,
                isrc=filing.track.isrc,
                artist_name=filing.track.artist,
            )
            for filing in brought
        ]
        single = album.album is None
        async with self._session_factory() as session:
            request = await repository.create_request(
                session,
                telegram_user_id,
                SOURCE_TYPE,
                text_query=relative(album.folder, root),
                parent_request_id=parent_request_id,
                status=STATUS_IMPORTING,
                request_type="track" if single else "album",
                artist_name=album.artist,
                album_name=album.album,
                track_title=tracks[0].title if single else None,
            )
            filed.request_id = str(request.id)
        await self._pipeline.finish_import(
            filed.request_id,
            tracks,
            album.artist,
            album.album,
            translate=options.translate,
            polish=False,
        )

    @staticmethod
    def _tidy(filed: FiledAlbum, root: Path) -> None:
        """After a move: the lyrics and covers go too, and emptied folders."""
        gone = [
            filing.track.path
            for filing in filed.filings
            if filing.outcome in (Outcome.IMPORTED, Outcome.REPLACED)
            and not filing.track.path.exists()
        ]
        for filing in filed.filings:
            beside = belongings.lyrics_beside(filing.track.path)
            if filing.lyrics_taken and filing.track.path in gone and beside:
                beside.unlink(missing_ok=True)
                if beside.suffix.lower() in (".ttml", ".elrc"):
                    # they say the same without the times of words
                    for other in (".elrc", ".lrc"):
                        beside.with_suffix(other).unlink(missing_ok=True)
        for folder in dict.fromkeys(source.parent for source in gone):
            belongings.remove_used_cover(folder, filed.folder)
            placing.remove_empty(folder, root)
        if gone and filed.album.folder != root:
            belongings.remove_used_cover(filed.album.folder, filed.folder)
            placing.remove_empty(filed.album.folder, root)


def _is_wrong(value: str) -> bool:
    text = " ".join(value.split())
    if re.fullmatch(r"\d+(?:/\d+)?", text):
        return False  # a number, maybe with the total
    return usable(text, title=True) != text


def relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
