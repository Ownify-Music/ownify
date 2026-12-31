"""One list of checks: asked by a person, watched by the server.

A :class:`Check` asks one thing and answers with a problem code, so every
client has the text in its reader's language. The checks of a module come from
``ExtensionRegistry.add_checks``.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.core.problems import Problem

logger = logging.getLogger(__name__)

# a check that takes longer has failed
TIMEOUT_SECONDS = 20.0


class CheckState(StrEnum):
    OK = "ok"
    # switched off on purpose
    OFF = "off"
    # works, but something is missing
    WARNING = "warning"
    FAILED = "failed"


@dataclass(frozen=True)
class CheckAnswer:
    """What a check found; ``code`` says why it is not ``ok``."""

    state: CheckState = CheckState.OK
    code: str | None = None
    params: Mapping[str, Any] = field(default_factory=dict)


OK = CheckAnswer()
OFF = CheckAnswer(CheckState.OFF)


def failed(code: str, **params: Any) -> CheckAnswer:
    return CheckAnswer(CheckState.FAILED, str(code), params)


def warning(code: str, **params: Any) -> CheckAnswer:
    return CheckAnswer(CheckState.WARNING, str(code), params)


@dataclass(frozen=True)
class Check:
    """One thing that must work.

    Attributes:
        name: Its text is ``check-<name>`` of the core's catalogs, or
            ``<module>-check-<name>`` of a module's.
        ask: Looks now.
        label: A name that is the same in every language (a product), shown
            instead of the text.
        watched: Asked every few minutes; the administrators hear when it
            stops working.
    """

    name: str
    ask: Callable[[], Awaitable[CheckAnswer]]
    label: str | None = None
    watched: bool = False


@dataclass(frozen=True)
class CheckResult:
    """A check with its answer; ``extension`` = the module it belongs to."""

    name: str
    label: str | None
    extension: str | None
    watched: bool
    answer: CheckAnswer

    @property
    def key(self) -> str:
        return f"{self.extension}.{self.name}" if self.extension else self.name


# the module (None = the core) and its checks at this moment
Source = tuple[str | None, Callable[[], Sequence[Check]]]


class CheckBoard:
    """Asks the checks, side by side, and remembers the last answers."""

    def __init__(
        self,
        sources: Sequence[Source],
        clock: Callable[[], float] = time.monotonic,
        timeout: float = TIMEOUT_SECONDS,
    ) -> None:
        self._sources = list(sources)
        self._clock = clock
        self._timeout = timeout
        self._lock = asyncio.Lock()
        self._last: list[CheckResult] = []
        self._asked_at = -1.0
        # the last answer of each check, whoever asked
        self.known: dict[str, CheckResult] = {}

    async def look(self, max_age: float = 0) -> list[CheckResult]:
        """Every check; an answer not older than ``max_age`` seconds will do."""
        called = self._clock()
        async with self._lock:
            # somebody else may have asked while this one waited
            fresh_from = called - max_age
            if self._asked_at < 0 or self._asked_at < fresh_from:
                started = self._clock()
                self._last = await self._ask(watched_only=False)
                self._asked_at = started
            return self._last

    async def look_at_watched(self) -> list[CheckResult]:
        """Only what is watched."""
        return await self._ask(watched_only=True)

    async def _ask(self, *, watched_only: bool) -> list[CheckResult]:
        jobs = [
            self._answer(owner, check)
            for owner, check in self._checks()
            if check.watched or not watched_only
        ]
        results = list(await asyncio.gather(*jobs))
        self.known.update({result.key: result for result in results})
        return results

    def _checks(self) -> list[tuple[str | None, Check]]:
        found: list[tuple[str | None, Check]] = []
        for owner, checks in self._sources:
            try:
                found += [(owner, check) for check in checks()]
            except Exception:  # noqa: BLE001 - the others are still asked
                logger.exception("the checks of %s are not known", owner or "the core")
        return found

    async def _answer(self, owner: str | None, check: Check) -> CheckResult:
        try:
            answer = await asyncio.wait_for(check.ask(), self._timeout)
        except TimeoutError:
            answer = failed(Problem.NO_ANSWER)
        except Exception:  # noqa: BLE001 - a broken check is an answer too
            logger.exception("check %s failed", check.name)
            answer = failed(Problem.UNEXPECTED)
        return CheckResult(check.name, check.label, owner, check.watched, answer)
