"""Words of an artist's songs that are always translated the same way.

A glossary belongs to an artist and a target language and is shared by all
users. A translation is told only the terms its song contains, so a new term
changes the request to the model, and with it the remembered answer, of no
other song. Nothing is translated again by itself.
"""

from __future__ import annotations

import asyncio
import re
import time
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import repository
from app.db.models import GlossaryTerm, _utc_now
from app.library.lookup import first_artist
from app.library.names import fold
from app.lyrics.language import normalize_language_code
from app.lyrics.lyrics_reader import read_lyrics
from app.lyrics.prompts import LANGUAGE_MAP, PromptTerm
from app.lyrics.repeated_lines import folded, line_key

MAX_TERMS = 200
MAX_TEXT = 80
MAX_ARTIST = 200
#: As many terms are told for one song.
MAX_PROMPT_TERMS = 40
MAX_HINTS = 10
MAX_HINT_FILES = 300
HINTS_SECONDS = 600.0
_MAX_FILES = 2000
_HINT_ARTISTS = 50

# scripts that put no space between words, or hang endings onto them: the
# CJK symbols, kana, ideographs, hangul, and the scripts of South-East Asia
_NO_BORDERS_RE = re.compile(
    "[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3005-\u30ff\u3400-\u9fff"
    "\uac00-\ud7af\uf900-\ufaff\U00020000-\U0003ffff]"
)
# the reading the translation puts behind an original: "風 (kaze)"
_READING_RE = re.compile(r"\s*\([^()]*\)$")


class GlossaryError(Exception):
    """A term that cannot be saved; ``reason`` names why."""

    INVALID = "invalid"
    FULL = "full"
    NOT_FOUND = "not_found"

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


class Hint(NamedTuple):
    """A line the artist's songs share and their translations do not."""

    original: str
    translations: list[str]
    songs: int


def contains(text: str, key: str) -> bool:
    """Whether folded ``text`` has ``key`` as words of its own.

    In a script without spaces it may stand anywhere.
    """
    start = text.find(key)
    while key and start >= 0:
        end = start + len(key)
        if _border(key[0], text[start - 1 : start]) and _border(
            key[-1], text[end : end + 1]
        ):
            return True
        start = text.find(key, start + 1)
    return False


def _border(inside: str, outside: str) -> bool:
    return (
        not outside
        or not _is_letter(outside)
        or not _is_letter(inside)
        or _NO_BORDERS_RE.match(inside) is not None
    )


def _is_letter(char: str) -> bool:
    return unicodedata.category(char)[0] in "LMN"


def artist_keys(artist: str) -> list[str]:
    """Whose terms count for a song: the artist's and, of several, the first one's."""
    keys = (fold(artist), fold(first_artist(artist)))
    return [key for key in dict.fromkeys(keys) if key]


class Glossary:
    """The table ``glossary_terms`` and what it means for the library."""

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], music_dir: Path
    ) -> None:
        self._session_factory = session_factory
        self._music_dir = music_dir
        self._lock = asyncio.Lock()
        self._hints: dict[tuple[str, str], tuple[float, list[Hint]]] = {}

    async def terms_in(
        self, artist: str, language: str, text: str
    ) -> tuple[PromptTerm, ...]:
        """The terms a song contains, longest first: the same for the same song."""
        keys = artist_keys(artist)
        if not keys:
            return ()
        async with self._session_factory() as session:
            rows = await repository.list_glossary_terms(
                session, keys, normalize_language_code(language)
            )
        if not rows:
            return ()
        song = folded(text)
        # what the joint artist's own glossary says comes before the first one's
        rows.sort(key=lambda row: keys.index(row.artist_key))
        found: dict[str, GlossaryTerm] = {}
        for row in rows:
            if contains(song, row.original_key):
                found.setdefault(row.original_key, row)
        chosen = sorted(
            found.values(), key=lambda row: (-len(row.original_key), row.original_key)
        )
        return tuple(
            PromptTerm(row.original, row.translation, row.note or "")
            for row in chosen[:MAX_PROMPT_TERMS]
        )

    async def artists(self) -> list[repository.GlossaryArtist]:
        """The artists with terms."""
        async with self._session_factory() as session:
            return await repository.list_glossary_artists(session)

    async def terms(self, artist: str, language: str) -> list[GlossaryTerm]:
        """The artist's own terms for a language."""
        async with self._session_factory() as session:
            return await repository.list_glossary_terms(
                session, [_artist_key(artist)], _language(language)
            )

    async def save(
        self,
        *,
        artist: str,
        language: str,
        original: str,
        translation: str,
        note: str | None,
        telegram_user_id: int,
        term_id: int | None = None,
    ) -> GlossaryTerm:
        """Add a term, or change the one with this original or ``term_id``.

        Raises:
            GlossaryError: ``invalid``, ``full`` or ``not_found``.
        """
        key, language = _artist_key(artist), _language(language)
        original, translation = _words(original), _words(translation)
        note = _text(note or "") or None
        original_key = folded(original)
        async with self._lock, self._session_factory() as session:
            rows = await repository.list_glossary_terms(session, [key], language)
            changed = next((row for row in rows if row.id == term_id), None)
            if term_id is not None and changed is None:
                raise GlossaryError(GlossaryError.NOT_FOUND, "There is no such term")
            same = next((row for row in rows if row.original_key == original_key), None)
            term = same or changed
            if term is None:
                if len(rows) >= MAX_TERMS:
                    raise GlossaryError(GlossaryError.FULL, "The glossary is full")
                term = GlossaryTerm(artist_key=key, language=language)
                session.add(term)
            elif changed is not None and changed is not term:
                # renamed to a word that has a term: one of them is left
                await session.delete(changed)
            term.artist_name = _text(artist, MAX_ARTIST)
            term.original_key, term.original = original_key, original
            term.translation, term.note = translation, note
            term.telegram_user_id = telegram_user_id
            term.updated_at = _utc_now()
            await session.commit()
            return term

    async def delete(self, term_id: int) -> None:
        """Forget a term.

        Raises:
            GlossaryError: ``not_found``.
        """
        async with self._lock, self._session_factory() as session:
            if not await repository.delete_glossary_term(session, term_id):
                raise GlossaryError(GlossaryError.NOT_FOUND, "There is no such term")

    async def affected(self, term: GlossaryTerm) -> int:
        """How many translated songs of the artist contain the term.

        A file with the translation alone does not tell; its original is
        known while the lyrics search remembers it.
        """
        files = await self._files(term.artist_key, term.language, _MAX_FILES)
        async with self._session_factory() as session:
            found = await repository.list_found_lyrics(session, [term.artist_key])
        key = term.original_key

        def count() -> int:
            return sum(
                contains(folded(self._original(file, found)), key) for file in files
            )

        return await asyncio.to_thread(count)

    async def hints(self, artist: str, language: str) -> list[Hint]:
        """Lines several songs share, translated differently; no terms among them."""
        key, language = _artist_key(artist), _language(language)
        taken = {row.original_key for row in await self.terms(artist, language)}
        hints = [
            hint
            for hint in await self._shared_lines(key, language)
            if folded(hint.original) not in taken
        ]
        return hints[:MAX_HINTS]

    async def _shared_lines(self, key: str, language: str) -> list[Hint]:
        known = self._hints.get((key, language))
        if known and time.monotonic() - known[0] < HINTS_SECONDS:
            return known[1]
        files = await self._files(key, language, MAX_HINT_FILES)
        hints = await asyncio.to_thread(self._compare, files)
        while len(self._hints) >= _HINT_ARTISTS:
            self._hints.pop(next(iter(self._hints)))
        self._hints[key, language] = (time.monotonic(), hints)
        return hints

    async def _files(
        self, key: str, language: str, limit: int
    ) -> list[repository.TranslatedFile]:
        async with self._session_factory() as session:
            names = [
                name
                for name in await repository.list_artist_spellings(session)
                if key in artist_keys(name)
            ]
            if not names:
                return []
            return await repository.list_translated_files(
                session, names, language, limit=limit
            )

    def _original(self, file: repository.TranslatedFile, found: dict[str, str]) -> str:
        lyrics = read_lyrics(file.path, self._music_dir)
        if lyrics is not None and lyrics.bilingual:
            return "\n".join(line.text for line in lyrics.lines)
        return found.get(fold(file.title), "")

    def _compare(self, files: Iterable[repository.TranslatedFile]) -> list[Hint]:
        originals: dict[str, str] = {}
        songs: dict[str, set[str]] = defaultdict(set)
        # original → folded translation → the translation as written first
        translations: dict[str, dict[str, str]] = defaultdict(dict)
        for file in files:
            lyrics = read_lyrics(file.path, self._music_dir)
            for line in lyrics.lines if lyrics is not None else ():
                original = _without_reading(line.text)
                key = line_key(original)
                if not key or not line.translation or len(original) > MAX_TEXT:
                    continue
                originals.setdefault(key, original)
                songs[key].add(file.path)
                translations[key].setdefault(
                    line_key(line.translation), line.translation
                )
        hints = [
            Hint(originals[key], list(found.values()), len(songs[key]))
            for key, found in translations.items()
            if len(found) > 1 and len(songs[key]) > 1
        ]
        hints.sort(key=lambda hint: (-len(hint.translations), -hint.songs))
        # some may become terms before the next look
        return hints[: MAX_HINTS * 3]


def _without_reading(text: str) -> str:
    return _READING_RE.sub("", text) if _NO_BORDERS_RE.search(text) else text


def _artist_key(artist: str) -> str:
    key = fold(artist)
    if not key:
        raise _invalid("The artist has no name")
    return key


def _language(language: str) -> str:
    code = normalize_language_code(language)
    if code not in LANGUAGE_MAP:
        raise _invalid("The language is unknown")
    return code


def _words(text: str) -> str:
    text = _text(text)
    if not any(map(_is_letter, text)):
        raise _invalid("The term has no words")
    return text


def _text(text: str, limit: int = MAX_TEXT) -> str:
    text = " ".join(text.split())
    if len(text) > limit or not text.isprintable():
        raise _invalid("The text is too long or no text")
    return text


def _invalid(message: str) -> GlossaryError:
    return GlossaryError(GlossaryError.INVALID, message)
