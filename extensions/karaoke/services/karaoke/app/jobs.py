"""The two actions: one job after another, a track after another."""

from __future__ import annotations

import asyncio
import logging
import tempfile
import threading
from contextlib import suppress
from pathlib import Path
from typing import Any, NamedTuple

from app import sound, voice
from app.core_client import CoreClient, CoreError, JobOverError
from app.lines import lines_of, read_tokens
from app.manifest import WORDS as WORDS_ACTION
from app.models import TOKENS, VOICE, WORDS, ModelError, ModelFile, ModelStore, load
from app.texts import text
from app.words import MismatchError, time_words

logger = logging.getLogger(__name__)

# how often a job says how far it is, and that it is alive when nothing moves
REPORT_SECONDS = 3.0
ALIVE_SECONDS = 60.0
# a mix or a concert as one file would need too much memory to be aligned
LONGEST_SECONDS = 20 * 60
_NAMED = 10
_NAME_LENGTH = 80
# of the time a track takes: separating, listening
_SEPARATING = 0.8


class BadCallError(Exception):
    """The call makes no sense; nothing was started."""


class StoppedError(Exception):
    """Nobody waits for the job any more."""


class TrackError(Exception):
    """Nothing was made for this track; ``reason`` is the id of a text."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Song(NamedTuple):
    title: str
    path: str


class State:
    """How far a job is; written by the thread that computes."""

    def __init__(self, songs: int, note: str) -> None:
        self.songs = songs
        self.index = 0
        self.note = note
        self.stopped = threading.Event()
        self._share = 0.0

    def reached(self, share: float) -> None:
        """So much of the current track is done."""
        if self.stopped.is_set():
            raise StoppedError
        self._share = min(1.0, share)

    def next(self) -> None:
        self.index += 1
        self._share = 0.0

    @property
    def percent(self) -> int:
        return min(99, int(100 * (self.index + self._share) / self.songs))


class JobRunner:
    """Runs the jobs one by one and reports their ends."""

    def __init__(self, core: CoreClient, store: ModelStore, threads: int) -> None:
        self._core = core
        self._store = store
        self._threads = threads
        # the models take all the processors a job may use
        self._turn = asyncio.Lock()
        self._running: dict[asyncio.Task[None], State] = {}

    def start(self, action: str, call: dict[str, Any]) -> None:
        """Begin an action, or put it behind the ones that run.

        Raises:
            BadCallError: its target has no files.
        """
        target = call.get("target") or {}
        songs = [
            Song(str(track.get("title") or track["path"]), track["path"])
            for track in target.get("tracks") or []
            if track.get("path")
        ]
        if not songs:
            raise BadCallError("no files")
        state = State(len(songs), text("waiting", call["locale"]))
        task = asyncio.create_task(self._run(action, call, songs, state))
        self._running[task] = state
        task.add_done_callback(lambda done: self._running.pop(done, None))

    async def stop(self) -> None:
        """Give up what still runs; the backend notices by its deadline."""
        for task, state in self._running.items():
            state.stopped.set()
            task.cancel()
        await asyncio.gather(*self._running, return_exceptions=True)

    async def _run(
        self, action: str, call: dict[str, Any], songs: list[Song], state: State
    ) -> None:
        job_id, locale = call["job_id"], call["locale"]
        work = asyncio.create_task(self._work(action, locale, songs, state))
        try:
            await self._tell(job_id, work, state)
            end = await work
        except JobOverError:
            state.stopped.set()
            with suppress(StoppedError):
                await work
            logger.info("job %s is not waited for any more", job_id)
            return
        except asyncio.CancelledError:
            state.stopped.set()
            work.cancel()
            raise
        except ModelError as error:
            logger.warning("job %s: %s", job_id, error)
            end = {"error": {"message": text("no-models", locale)}}
        except Exception:
            logger.exception("job %s failed", job_id)
            end = {"error": {"message": text("failed", locale)}}
        await self._core.finish(job_id, end)

    async def _tell(self, job_id: str, work: asyncio.Task[Any], state: State) -> None:
        told, silent = None, 0.0
        while not work.done():
            now = (state.percent, state.note)
            if now != told or silent >= ALIVE_SECONDS:
                await self._core.progress(job_id, *now)
                told, silent = now, 0.0
            await asyncio.wait([work], timeout=REPORT_SECONDS)
            silent += REPORT_SECONDS

    async def _work(
        self, action: str, locale: str, songs: list[Song], state: State
    ) -> dict[str, Any]:
        async with self._turn:
            state.reached(0)
            state.note = text("loading", locale)
            tools = await asyncio.to_thread(self._tools, action, locale, state)
            missed: dict[str, list[str]] = {}
            for song in songs:
                state.note = text("working", locale).replace(
                    "{title}", song.title[:_NAME_LENGTH]
                )
                try:
                    await self._track(action, song, tools, state)
                    logger.info("%s made for %s", action, song.path)
                except TrackError as error:
                    logger.info("no %s for %s: %s", action, song.path, error)
                    missed.setdefault(error.reason, []).append(song.title)
                state.next()
        return _end(action, locale, len(songs), missed)

    # ─── A track ──────────────────────────────────────────────────────────────

    def _tools(self, action: str, locale: str, state: State) -> dict[str, Any]:
        def told(there: int, total: int) -> None:
            state.reached(0)
            state.note = (
                text("fetching", locale)
                .replace("{there}", str(there))
                .replace("{total}", str(total))
            )

        def loaded(file: ModelFile) -> Any:
            return load(self._store.path(file, told), self._threads)

        tools = {"voice": loaded(VOICE)}
        if action == WORDS_ACTION:
            tools["words"] = loaded(WORDS)
            tools["tokens"] = read_tokens(self._store.path(TOKENS, told))
        return tools

    async def _track(
        self, action: str, song: Song, tools: dict[str, Any], state: State
    ) -> None:
        try:
            lines = None
            if action == WORDS_ACTION:
                lines = lines_of(await self._core.lyrics(song.path) or [])
                if not lines:
                    raise TrackError("no-lyrics")
            with tempfile.TemporaryDirectory(prefix="karaoke-") as folder:
                source = Path(folder) / f"song{Path(song.path).suffix}"
                await self._core.fetch(song.path, source)
                found = await asyncio.to_thread(sound.probe, source)
                if found.seconds > LONGEST_SECONDS:
                    raise TrackError("too-long")
                if lines is None:
                    made = Path(folder) / "instrumental.flac"
                    await asyncio.to_thread(
                        voice.without_voice, source, made, tools["voice"],
                        deep=found.deep,
                        told=lambda done: state.reached(done / found.seconds),
                    )  # fmt: skip
                    await self._core.store_instrumental(song.path, made)
                    return
                timed = await asyncio.to_thread(
                    _time, source, found.seconds, lines, tools, state
                )
            await self._core.store_words(song.path, round(found.seconds * 1000), timed)
        except MismatchError as error:
            logger.info("%s: %s", song.path, error)
            raise TrackError("mismatch") from None
        except CoreError as error:
            logger.warning("%s: %s", song.path, error)
            # the lyrics or the file changed while this was working
            changed = error.status in (404, 409, 422)
            raise TrackError("changed" if changed else "not-made") from None
        except (sound.SoundError, OSError) as error:
            logger.warning("%s: %s", song.path, error)
            raise TrackError("not-made") from None


def _time(
    source: Path, seconds: float, lines: list[Any], tools: dict[str, Any], state: State
) -> list[dict[str, Any]]:
    speech = voice.only_voice(
        source, source.with_name("voice.raw"), tools["voice"],
        lambda done: state.reached(_SEPARATING * done / seconds),
    )  # fmt: skip
    return time_words(
        speech, lines, tools["tokens"], tools["words"],
        lambda done: state.reached(
            _SEPARATING + (1 - _SEPARATING) * done / seconds
        ),
    )  # fmt: skip


def _end(
    action: str, locale: str, songs: int, missed: dict[str, list[str]]
) -> dict[str, Any]:
    made = songs - sum(map(len, missed.values()))
    if songs == 1 and missed:
        return {"error": {"message": text(next(iter(missed)), locale)}}
    said = [text(f"{action}-made", locale)] if made else []
    if songs > 1:
        said.append(
            text("tracks", locale)
            .replace("{made}", str(made))
            .replace("{all}", str(songs))
        )
    for reason, titles in missed.items():
        named = "\n".join(f"• {title[:_NAME_LENGTH]}" for title in titles[:_NAMED])
        more = "\n…" if len(titles) > _NAMED else ""
        said.append(f"{text(reason, locale)}\n{named}{more}")
    message = "\n\n".join(said)
    if not made:
        return {"error": {"message": message}}
    return {"result": {"message": message, "data": {"made": made, "tracks": songs}}}
