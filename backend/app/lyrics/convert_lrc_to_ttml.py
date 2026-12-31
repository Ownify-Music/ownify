"""Turn the ``.lrc`` files of the library into ``.ttml``.

    docker compose exec backend python -m app.lyrics.convert_lrc_to_ttml --dry-run
    docker compose exec backend python -m app.lyrics.convert_lrc_to_ttml --rescan

An ``.lrc`` holds the translation in or under the line that is sung, so a
player cannot tell them apart; a ``.ttml`` keeps them, and the readings of
signs, in blocks of their own. The words of an ``.elrc`` go into the same
file. Plain ``.txt`` lyrics stay, unless an ``.elrc`` has times for them.

The old files are removed once the new one is written and read back;
``--keep`` leaves them. The database learns of the new files at once, so the
backend may run meanwhile, and a conversion that was interrupted can simply be
started again.

Exit codes: ``0`` everything is converted, ``3`` some files were left as they
are, ``2`` it could not be started.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from collections import Counter
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import get_settings
from app.core.navidrome_client import NavidromeClient
from app.db import repository
from app.db.base import SessionFactory, engine
from app.db.models import Track
from app.library.audio_files import AUDIO_SUFFIXES, length_ms
from app.lyrics.language import detect_language
from app.lyrics.lyrics_files import LRC_SUFFIX, PLAIN_SUFFIX, SYNCED_SUFFIX
from app.lyrics.word_files import (
    CHANGING,
    WORDS_SUFFIX,
    Languages,
    copy_to_instrumental,
    gather,
    languages_of,
    read_document,
    write_lines,
)
from app.lyrics.word_lines import WordLine

OK, REFUSED, LEFT = 0, 2, 3
CONVERTED, ALREADY, UNREADABLE, FAILED = "converted", "already", "no times", "failed"


class Known(NamedTuple):
    """What the database knows about a lyrics file."""

    source_language: str | None = None
    translated_as: str | None = None
    seconds: int | None = None


class Converter:
    """Converts the files below a folder, one track after another."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        dry_run: bool = False,
        keep: bool = False,
    ) -> None:
        self._session_factory = session_factory
        self._dry_run = dry_run
        self._keep = keep

    async def run(self, folder: Path) -> Counter[str]:
        """Convert everything below ``folder``; how many ended in which way."""
        counts: Counter[str] = Counter()
        for track in await asyncio.to_thread(lambda: [*tracks_below(folder)]):
            try:
                outcome, told = await self._convert(track)
            except OSError as error:
                outcome, told = FAILED, str(error)
            counts[outcome] += 1
            name = track.relative_to(folder).as_posix()
            print(f"{outcome}: {name}" + (f" ({told})" if told else ""), flush=True)
        return counts

    async def _convert(self, track: Path) -> tuple[str, str]:
        old = _files_of(track)
        known = await self._known(old)
        outcome, told = await asyncio.to_thread(self._write, track, known)
        if self._dry_run or outcome not in (CONVERTED, ALREADY):
            return outcome, told
        new = str(track.with_suffix(SYNCED_SUFFIX))
        async with self._session_factory() as session:
            for path in old:
                await repository.move_lyrics_file(session, str(path), new)
        if not self._keep:
            for path in old:
                await asyncio.to_thread(path.unlink, missing_ok=True)
        await asyncio.to_thread(copy_to_instrumental, track)
        return outcome, told

    def _write(self, track: Path, known: Known) -> tuple[str, str]:
        with CHANGING:
            if read_document(track) is not None:
                return ALREADY, "there is a .ttml already"
            lines = gather(track)
            if not lines:
                return UNREADABLE, ""
            if not self._dry_run:
                write_lines(
                    track,
                    lines,
                    _languages(known, lines),
                    length=_length_of(track) or (known.seconds or 0) * 1000 or None,
                    keep_others=True,
                )
                written = read_document(track)
                if written is None or len(written.lines) != len(lines):
                    track.with_suffix(SYNCED_SUFFIX).unlink(missing_ok=True)
                    return FAILED, "the new file cannot be read back"
        told = [f"{len(lines)} lines"]
        for name, there in (
            ("words", any(line.words for line in lines)),
            ("translation", any(line.translation for line in lines)),
            ("reading", any(line.reading for line in lines)),
        ):
            told += [name] if there else []
        return CONVERTED, ", ".join(told)

    async def _known(self, files: Sequence[Path]) -> Known:
        stmt = (
            select(Track.source_language, Track.translated_as, Track.duration)
            .where(Track.lyrics_file_path.in_([str(path) for path in files]))
            .order_by(Track.translated_as.is_(None), Track.id.desc())
            .limit(1)
        )
        async with self._session_factory() as session:
            row = (await session.execute(stmt)).first()
        return Known(*row) if row is not None else Known()


def tracks_below(folder: Path) -> Iterator[Path]:
    """Every track with an ``.lrc`` or ``.elrc``, by the name of that file."""
    seen: set[Path] = set()
    for path in sorted(folder.rglob("*")):
        if path.suffix not in (LRC_SUFFIX, WORDS_SUFFIX) or path.name.startswith("."):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        track = path.with_suffix(LRC_SUFFIX)
        if track not in seen:
            seen.add(track)
            yield track


def _files_of(track: Path) -> list[Path]:
    """What becomes the ``.ttml``; a ``.txt`` only where its words have times."""
    lrc, words, plain = (
        track.with_suffix(suffix) for suffix in (LRC_SUFFIX, WORDS_SUFFIX, PLAIN_SUFFIX)
    )
    return [path for path in (lrc if lrc.exists() else plain, words) if path.exists()]


def _languages(known: Known, lines: Sequence[WordLine]) -> Languages:
    """The languages of the lines: from the database, else by their text."""
    original, translation = languages_of(known.source_language, known.translated_as)
    translated = "\n".join(line.translation or "" for line in lines)
    if translated.strip():
        translation = translation or detect_language(translated)
    elif translation:
        # only the translation is there, and the database knows its language
        return Languages(original, translation)
    sung = "\n".join(line.text for line in lines)
    return Languages(original or detect_language(sung), translation)


def _length_of(track: Path) -> int:
    for suffix in AUDIO_SUFFIXES:
        audio = track.with_suffix(suffix)
        if audio.is_file():
            return length_ms(audio)
    return 0


async def _known_rows(session_factory: async_sessionmaker[AsyncSession]) -> int:
    async with session_factory() as session:
        return (await session.execute(select(func.count(Track.id)))).scalar_one()


async def _rescan() -> bool:
    settings = get_settings()
    async with NavidromeClient(
        settings.navidrome_url, settings.navidrome_user, settings.navidrome_password
    ) as navidrome:
        return await navidrome.start_scan()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.lyrics.convert_lrc_to_ttml",
        description="Turn the .lrc files of the library into .ttml.",
    )
    parser.add_argument("folder", nargs="?", help="only this folder (MUSIC_DIR)")
    parser.add_argument(
        "--dry-run", action="store_true", help="only tell what would be converted"
    )
    parser.add_argument("--keep", action="store_true", help="leave the old files")
    parser.add_argument(
        "--rescan", action="store_true", help="have Navidrome scan the library after it"
    )
    return parser


def _become_the_backend() -> None:
    """``docker compose exec`` is root; the files belong to the backend's user."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        os.setgroups([])
        os.setgid(int(os.environ.get("PGID") or 1000))
        os.setuid(int(os.environ.get("PUID") or 1000))


async def _run(args: argparse.Namespace) -> int:
    music = Path(get_settings().music_dir)
    folder = music / args.folder if args.folder else music
    if not folder.is_dir() or not folder.resolve().is_relative_to(music.resolve()):
        print(f"not a folder of the library: {folder}", file=sys.stderr)
        return REFUSED
    try:
        await _known_rows(SessionFactory)
        converter = Converter(SessionFactory, dry_run=args.dry_run, keep=args.keep)
        counts = await converter.run(folder)
    except SQLAlchemyError as error:
        print(f"the database cannot be used: {error}", file=sys.stderr)
        return REFUSED
    finally:
        await engine.dispose()
    print(
        ("would be converted" if args.dry_run else "converted")
        + f": {counts[CONVERTED]}, had a .ttml: {counts[ALREADY]}, "
        f"left as they are: {counts[UNREADABLE] + counts[FAILED]}"
    )
    if args.rescan and not args.dry_run:
        print("Navidrome scans" if await _rescan() else "Navidrome was not asked")
    return LEFT if counts[UNREADABLE] + counts[FAILED] else OK


def main(argv: Sequence[str] | None = None) -> int:
    """The command line; the exit code."""
    args = _parser().parse_args(argv)
    _become_the_backend()
    return asyncio.run(_run(args))


if __name__ == "__main__":
    sys.exit(main())
