"""Multi-provider lyrics fetching service.

:class:`LyricsProvider` wraps the synchronous ``syncedlyrics`` library, which
searches several lyrics providers (LRCLIB, Musixmatch, NetEase, Genius)
behind a single search call. The library performs blocking HTTP
requests and parsing, so every search runs on a worker thread and is
bounded by a wall-clock timeout: the asyncio event loop is never blocked and
a hung provider can never stall the pipeline.

A timeout cannot stop a thread, so searches do NOT use the default executor
(shared with every other ``asyncio.to_thread`` call): a provider that hangs
would pin its worker until the library gives up and could exhaust the pool.
Each search gets its own daemon thread, at most ``SEARCH_THREADS`` at once;
a search waits for a free slot within its own timeout. Hung searches can
therefore hold at most ``SEARCH_THREADS`` threads, never block other
off-loop work, and never delay process exit.

The library is asked for one provider at a time, in its own order, so it is
known who found the lyrics, who had none and who failed.

Answers of the search are remembered (:mod:`app.lyrics.lyrics_cache`): what
was found, and that nothing was. A search during which a provider failed is
no answer: a miss of it is not remembered.

Every failure mode degrades to ``None`` — a miss (``None``/empty result), a
transport exception (all providers unreachable), and a timeout are all
reported as "no lyrics found" so callers can mark the track ``not_found``
instead of crashing the lyrics pipeline.

Lyrics sources (:mod:`app.lyrics.run_hooks`): a track with a source
reference ``(source, track_id)`` asks the extensions' lyrics sources first.
Synced lyrics from one are used as they are; plain-only lyrics are kept
while ``syncedlyrics`` is still asked for synced ones; nothing falls back to
``syncedlyrics``. Every result says where it came from (``source``: the
source's name or ``syncedlyrics``).
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import logging
import re
import threading
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any

from app.config import Settings
from app.core import journal
from app.db.lyrics_statuses import LYRICS_PLAIN, LYRICS_SYNCED
from app.db.models import CachedLyrics
from app.lyrics.lyrics_cache import CacheUse, LyricsCache
from app.lyrics.lyrics_sites import LYRICS_SITES, sites_of
from app.lyrics.word_lyrics import (
    has_word_times,
    lines_only,
    parse_words,
    serialize_words,
)

logger = logging.getLogger(__name__)

_UNKNOWN_PROVIDER = "unknown"
SOURCE_SYNCEDLYRICS = "syncedlyrics"
_KIND_NOTHING = "none"

# more than any song has, with the times of its words
_MAX_CHARACTERS = 512 * 1024
_LRC_TIMESTAMP_RE = re.compile(r"\[\d{2}:\d{2}")

# Concurrent syncedlyrics searches (one daemon thread each).
SEARCH_THREADS = 4


@dataclass(frozen=True)
class LyricsResult:
    """A successful lyrics fetch.

    Attributes:
        kind: ``"synced"`` (``text`` is a raw LRC document) or ``"plain"``
            (``text`` is unsynced plain text).
        text: Raw LRC string (synced) or plain text (plain).
        provider: Who had them: the name of a lyrics site or source;
            ``"unknown"`` for lyrics remembered by older versions.
        source: Where the lyrics came from — ``syncedlyrics`` or the source
            name of a lyrics source; stored as ``tracks.lyrics_source``.
        words: The same lyrics with times of words (enhanced LRC), when the
            provider has them.
    """

    kind: str
    text: str
    provider: str
    source: str = SOURCE_SYNCEDLYRICS
    words: str | None = None


@dataclass(frozen=True)
class LyricsSearch:
    """What one search gave; ``answered`` = every provider asked replied."""

    result: LyricsResult | None
    answered: bool


@dataclass(frozen=True)
class _Found:
    """The library's answer: the text, whose it is, and how many failed."""

    text: str | None
    provider: str
    errors: int


class _ProviderErrors(logging.Handler):
    """Counts the errors the library logs on this thread.

    ``syncedlyrics`` swallows a provider's exception and only logs it, so its
    ``None`` may mean "nothing found" as well as "nobody could be asked".
    """

    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self.count = 0
        self._thread = threading.get_ident()

    def emit(self, record: logging.LogRecord) -> None:
        if record.thread == self._thread:
            self.count += 1


@contextlib.contextmanager
def _provider_errors() -> Iterator[_ProviderErrors]:
    errors = _ProviderErrors()
    library = logging.getLogger("syncedlyrics")
    library.addHandler(errors)
    try:
        yield errors
    finally:
        library.removeHandler(errors)


def _parse_allowlist(raw: str) -> tuple[str, ...]:
    """Split a comma-separated provider allowlist into a deduplicated tuple."""
    seen: dict[str, None] = {}
    for part in raw.split(","):
        name = part.strip().lower()
        if name:
            seen[name] = None
    return tuple(seen)


def _from_cache(cached: CachedLyrics) -> LyricsResult | None:
    """The remembered lyrics; ``None`` for a remembered "nothing"."""
    if cached.kind == _KIND_NOTHING or not cached.text:
        return None
    return _result(cached.kind, cached.text, cached.provider or _UNKNOWN_PROVIDER)


def _result(kind: str, text: str, provider: str) -> LyricsResult:
    """A result whose ``text`` has no times of words, whatever came."""
    if kind != LYRICS_SYNCED or not has_word_times(text):
        return LyricsResult(kind=kind, text=text, provider=provider)
    lines = parse_words(text)
    return LyricsResult(kind, lines_only(lines), provider, words=serialize_words(lines))


def _tidy_word_times(text: str) -> str:
    """The library's enhanced LRC without the spaces it adds around words.

    It writes ``<time> word `` for a word as for a space between two, so a
    song sung by syllables would otherwise fall apart.
    """
    if not has_word_times(text):
        return text

    def tidy(line: str) -> str:
        head, *words = re.split(r"(?=<\d)", line)
        return head + "".join(re.sub(r"^(<[^>]*>) (.*?) ?$", r"\1\2", w) for w in words)

    return "\n".join(tidy(line.rstrip("\r")) for line in text.split("\n"))


class LyricsProvider:
    """Async facade over the synchronous ``syncedlyrics`` search call."""

    def __init__(
        self,
        settings: Settings,
        sources: Sequence[Any] = (),
        cache: LyricsCache | None = None,
    ) -> None:
        """Read the provider allowlist and the per-search budget from settings.

        ``sources`` are the extensions' lyrics sources, asked first for a
        track with a source reference; ``cache`` remembers the answers of the
        search.
        """
        self._cache = cache
        self._sources = tuple(sources)
        self._providers: tuple[str, ...] = _parse_allowlist(settings.lyrics_providers)
        self._timeout: float = float(settings.lyrics_provider_timeout)
        self._slots = asyncio.Semaphore(SEARCH_THREADS)
        logger.info(
            "lyrics provider initialised (providers=%s, timeout=%.0fs)",
            ", ".join(self._providers) if self._providers else "defaults",
            self._timeout,
        )
        unknown = set(self._providers) - {site.name for site in LYRICS_SITES}
        if unknown:
            logger.error(
                "LYRICS_PROVIDERS: unknown and skipped: %s", ", ".join(sorted(unknown))
            )

    @property
    def providers(self) -> tuple[str, ...]:
        """Configured provider allowlist; empty tuple means library defaults."""
        return self._providers

    @property
    def timeout(self) -> float:
        """Per-search wall-clock budget in seconds."""
        return self._timeout

    # ─── Public API ───────────────────────────────────────────────────────────

    async def get_best(
        self,
        artist: str,
        track: str,
        album: str,
        duration: int | None,
        source: tuple[str, str] | None = None,
        use: CacheUse = CacheUse.ANY,
    ) -> LyricsResult | None:
        """Return synced lyrics when available, otherwise plain lyrics.

        ``source`` = ``(service, track_id)`` asks that service first; ``use``
        says what of the remembered answers counts.
        """
        from_source = await self._from_source(source)
        if from_source is not None and from_source.kind == LYRICS_SYNCED:
            return from_source
        names = (artist, track, album, duration)
        cached = await self._cached(names, use)
        if cached is not None:
            result = _from_cache(cached)
            if result is None or result.kind == LYRICS_PLAIN:
                return from_source or result
            return result
        term = f"{artist} {track}".strip()
        synced = await self._search(term, plain_only=False)
        if synced.result is not None:
            await self._remember(names, synced.result)
            return synced.result
        if from_source is not None:
            return from_source
        plain = await self._search(term, plain_only=True)
        if synced.answered and plain.answered:
            await self._remember(names, plain.result)
        return plain.result

    async def _cached(
        self, names: tuple[str, str, str, int | None], use: CacheUse
    ) -> CachedLyrics | None:
        """The remembered answer ``use`` lets count."""
        if self._cache is None or use is CacheUse.SKIP:
            return None
        cached = await self._cache.find(*names)
        if (
            cached is not None
            and cached.kind == _KIND_NOTHING
            and use is CacheUse.FOUND
        ):
            return None
        return cached

    async def _remember(
        self, names: tuple[str, str, str, int | None], result: LyricsResult | None
    ) -> None:
        if self._cache is None:
            return
        if result is None:
            await self._cache.store(*names, kind=_KIND_NOTHING)
            return
        await self._cache.store(
            *names,
            kind=result.kind,
            text=result.words or result.text,
            provider=result.provider,
        )

    async def _from_source(self, source: tuple[str, str] | None) -> LyricsResult | None:
        """The first lyrics a lyrics source has for the reference."""
        if source is None:
            return None
        for lyrics_source in self._sources:
            try:
                found = await lyrics_source.fetch(source)
            except Exception:  # noqa: BLE001 - a broken source never stops a run
                logger.warning("lyrics source failed for %s", source, exc_info=True)
                continue
            if found is not None:
                return found
        return None

    # ─── Search internals ─────────────────────────────────────────────────────

    async def _search(self, term: str, *, plain_only: bool) -> LyricsSearch:
        """Run one bounded search and wrap a non-empty result."""
        target_kind = LYRICS_PLAIN if plain_only else LYRICS_SYNCED
        try:
            found = await asyncio.wait_for(
                self._thread_call(term, plain_only=plain_only),
                timeout=self._timeout,
            )
        except TimeoutError:
            logger.warning(
                "lyrics search timed out after %.2fs (target_kind=%s term=%s)",
                self._timeout,
                target_kind,
                term,
            )
            return LyricsSearch(None, answered=False)
        except Exception as error:  # noqa: BLE001 - degrade to a miss, never fail
            logger.warning(
                "lyrics search failed (target_kind=%s term=%s): %s",
                target_kind,
                term,
                error,
            )
            return LyricsSearch(None, answered=False)
        text = found.text
        if not isinstance(text, str) or not text.strip():
            logger.info(
                "lyrics search returned nothing (target_kind=%s term=%s)",
                target_kind,
                term,
            )
            return LyricsSearch(None, answered=not found.errors)
        if len(text) > _MAX_CHARACTERS:
            logger.warning("lyrics of %s refused: %d characters", term, len(text))
            return LyricsSearch(None, answered=True)
        has_timestamps = bool(_LRC_TIMESTAMP_RE.search(text))
        kind = LYRICS_SYNCED if has_timestamps else LYRICS_PLAIN
        result = _result(kind, _tidy_word_times(text), found.provider)
        logger.info(
            "lyrics found (kind=%s provider=%s term=%s chars=%d)",
            result.kind,
            result.provider,
            term,
            len(text),
        )
        return LyricsSearch(result, answered=not found.errors)

    async def _thread_call(self, term: str, *, plain_only: bool) -> _Found:
        """The answer of the first provider that has the lyrics."""
        names = [site.name for site in sites_of(self._providers)]

        def _blocking() -> _Found:
            import syncedlyrics

            wanted = (
                {"plain_only": True}
                if plain_only
                else {"synced_only": True, "enhanced": True}
            )
            failed = 0
            for name in names:
                with _provider_errors() as errors:
                    text = syncedlyrics.search(
                        search_term=term, providers=[name], **wanted
                    )
                found = isinstance(text, str) and bool(text.strip())
                journal.record(
                    "lyrics_search",
                    provider=name,
                    result="found"
                    if found
                    else "failed"
                    if errors.count
                    else "nothing",
                )
                failed += bool(errors.count)
                if found:
                    return _Found(text, name, failed)
            # nobody was asked: that is no answer either
            return _Found(None, _UNKNOWN_PROVIDER, failed if names else 1)

        return await self._run_in_search_thread(_blocking)

    async def _run_in_search_thread(self, func: Callable[[], _Found]) -> _Found:
        """Run ``func`` on a dedicated daemon thread holding one search slot.

        The slot is released by the thread itself when ``func`` returns, so a
        search abandoned by its timeout keeps its slot until the library
        call really ends. Cancelling the awaiting coroutine only stops the
        wait; the late result is discarded.
        """
        loop = asyncio.get_running_loop()
        await self._slots.acquire()
        future: asyncio.Future[Any] = loop.create_future()

        def _settle(result: Any, error: BaseException | None) -> None:
            self._slots.release()
            if future.done():
                return
            if error is not None:
                future.set_exception(error)
            else:
                future.set_result(result)

        # the thread knows which track it searches for
        context = contextvars.copy_context()

        def _runner() -> None:
            result: Any = None
            error: BaseException | None = None
            try:
                result = context.run(func)
            except BaseException as exc:  # noqa: BLE001 - handed to the loop
                error = exc
            with contextlib.suppress(RuntimeError):  # loop already closed
                loop.call_soon_threadsafe(_settle, result, error)

        try:
            threading.Thread(target=_runner, name="lyrics-search", daemon=True).start()
        except BaseException:
            self._slots.release()
            raise
        return await future
