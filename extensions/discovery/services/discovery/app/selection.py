"""A selection of tracks: the model proposes, a catalog confirms.

The model invents tracks now and then, so nothing it names is shown until a
catalog has it. Names and covers come from the catalog; the model's own words
are the reasons only.
"""

from __future__ import annotations

import asyncio
import logging
from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app import proposals
from app.catalogs import Catalog, CatalogError, CatalogTrack
from app.core_client import CoreClient, CoreError
from app.names import key
from app.proposals import Pair, Proposal

logger = logging.getLogger(__name__)

ROUNDS = 2
_MOST_REPEATS = 50
_ONE_ARTIST = 2

Tell = Callable[[int, str], Awaitable[None]]


class SelectionError(Exception):
    """Nothing to show; ``text_id`` says why."""

    def __init__(self, text_id: str) -> None:
        super().__init__(text_id)
        self.text_id = text_id


@dataclass(frozen=True)
class Wish:
    """What to look for."""

    basis: list[Pair]
    # picks of earlier selections
    shown: list[Pair]
    count: int
    distance: str
    # English name of the language of the reasons
    language: str


@dataclass(frozen=True)
class Pick:
    """A track that exists and is not in the library."""

    track: CatalogTrack
    reason: str

    def as_dict(self) -> dict[str, Any]:
        return {**self.track.as_dict(), "reason": self.reason}


class Selector:
    """Makes selections; it keeps nothing between two of them."""

    def __init__(self, core: CoreClient, catalogs: list[Catalog]) -> None:
        self._core = core
        self._catalogs = catalogs

    async def select(self, wish: Wish, tell: Tell) -> list[Pick]:
        """Up to ``wish.count`` picks, at least one.

        Raises:
            SelectionError: there is none, with the reason.
        """
        picks: list[Pick] = []
        refused = [*wish.basis, *wish.shown]
        for number in range(ROUNDS):
            await tell(10 + 45 * number, "thinking")
            try:
                proposed = await self._propose(wish, refused)
            except SelectionError:
                if picks:
                    break
                raise
            await tell(35 + 45 * number, "checking")
            new = _unseen(proposed, refused)
            refused += [(p.artist, p.title) for p in new]
            picks += await self._confirm(new, picks, wish)
            if len(picks) >= wish.count:
                break
        if not picks:
            raise SelectionError("nothing-found")
        return list(
            await asyncio.gather(*(self._complete(p) for p in picks[: wish.count]))
        )

    async def _propose(self, wish: Wish, refused: list[Pair]) -> list[Proposal]:
        """The model's tracks; one more try when its answer cannot be read."""
        for again in (False, True):
            system, user = proposals.prompt(
                wish.basis,
                # the latest say most about what not to name again
                refused[-_MOST_REPEATS:],
                wish.count * 2 + 2,
                wish.distance,
                wish.language,
                again=again,
            )
            try:
                answer = await self._core.ask(
                    system, user, proposals.TEMPERATURE, proposals.MAX_TOKENS
                )
            except CoreError as error:
                logger.warning("the language model: %s", error)
                reasons = {503: "no-llm", 429: "limit"}
                raise SelectionError(
                    reasons.get(error.status or 0, "llm-failed")
                ) from None
            found = proposals.read(answer)
            if found is not None:
                return found
        raise SelectionError("llm-failed")

    async def _confirm(
        self, proposed: list[Proposal], chosen: list[Pick], wish: Wish
    ) -> list[Pick]:
        """The proposed tracks that exist and are not owned.

        The first catalog is asked about all of them at once, the slow ones
        only about what it does not have, and only while picks are missing.
        """
        found, left, down = await self._ask_first(proposed)
        picks = await self._new(found, chosen, wish)
        try:
            for catalog in self._catalogs[1:]:
                for proposal in left:
                    if len(chosen) + len(picks) >= wish.count:
                        return picks
                    track = await catalog.find(proposal.artist, proposal.title)
                    if track:
                        extra = [Pick(track, proposal.reason)]
                        picks += await self._new(extra, [*chosen, *picks], wish)
        except CatalogError as error:
            logger.warning("a catalog does not answer: %s", error)
            if down and not (chosen or picks):
                raise SelectionError("catalogs-down") from None
        return picks

    async def _ask_first(
        self, proposed: list[Proposal]
    ) -> tuple[list[Pick], list[Proposal], bool]:
        """What the first catalog has, what is left, whether it never answered."""
        catalog = self._catalogs[0]
        answers = await asyncio.gather(
            *(catalog.find(p.artist, p.title) for p in proposed), return_exceptions=True
        )
        found, left, failures = [], [], 0
        for proposal, answer in zip(proposed, answers, strict=True):
            if isinstance(answer, CatalogTrack):
                found.append(Pick(answer, proposal.reason))
                continue
            if isinstance(answer, CatalogError):
                logger.warning("a catalog does not answer: %s", answer)
                failures += 1
            elif answer is not None:
                raise answer
            left.append(proposal)
        return found, left, bool(proposed) and failures == len(proposed)

    async def _new(
        self, found: list[Pick], chosen: list[Pick], wish: Wish
    ) -> list[Pick]:
        """Those that are neither shown, nor owned, nor too many of one artist."""
        seen = {key(*pair) for pair in (*wish.basis, *wish.shown)}
        seen |= {key(p.track.artist, p.track.title) for p in chosen}
        if not found:
            return []
        try:
            owned = await self._core.owned(
                [(p.track.artist, p.track.title) for p in found]
            )
        except CoreError as error:
            logger.warning("the library: %s", error)
            raise SelectionError("library-failed") from None
        artists = Counter(key(p.track.artist, "")[0] for p in chosen)
        picks = []
        for pick, album in zip(found, owned, strict=True):
            name = key(pick.track.artist, pick.track.title)
            if album or name in seen or artists[name[0]] >= _ONE_ARTIST:
                continue
            seen.add(name)
            artists[name[0]] += 1
            picks.append(pick)
        return picks

    async def _complete(self, pick: Pick) -> Pick:
        """The pick with what a search does not tell; without it when that fails."""
        catalog = next(c for c in self._catalogs if c.name == pick.track.source)
        try:
            return Pick(await catalog.complete(pick.track), pick.reason)
        except CatalogError as error:
            logger.warning("catalog %s: %s", catalog.name, error)
            return pick


def _unseen(proposed: list[Proposal], refused: list[Pair]) -> list[Proposal]:
    """The proposals without what was refused already and without repeats."""
    seen = {key(*pair) for pair in refused}
    new = []
    for proposal in proposed:
        name = key(proposal.artist, proposal.title)
        if name not in seen:
            seen.add(name)
            new.append(proposal)
    return new
