"""Per-user sliding-window rate limiter (in-memory, zero dependencies).

Keyed by ``(scope, telegram_user_id)`` — per-IP keying is useless inside the
Docker network where every request arrives from the same proxy container.
The limiter knows nothing about endpoints: callers pass a scope name and the
user id they have already parsed (request body or initData header).
"""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable

from app.config import Settings
from app.core.errors import RateLimitExceededError

_PERIOD_SECONDS: dict[str, int] = {
    "second": 1,
    "minute": 60,
    "hour": 3600,
    "day": 86400,
}


def parse_limit(spec: str) -> tuple[int, int]:
    """Parse a ``"N/period"`` limit string into ``(limit, window_seconds)``.

    Raises ``ValueError`` on any malformed input — a typo must fail fast at
    startup, never silently disable the protection.
    """
    try:
        count_part, period = spec.strip().split("/")
        count = int(count_part)
        window = _PERIOD_SECONDS[period]
    except (ValueError, KeyError) as error:
        valid = "|".join(sorted(_PERIOD_SECONDS))
        raise ValueError(
            f"Invalid rate limit {spec!r}: expected 'N/period' "
            f"with period in {{{valid}}}"
        ) from error
    if count <= 0:
        raise ValueError(f"Invalid rate limit {spec!r}: count must be positive")
    return count, window


class RateLimiter:
    """Sliding-window limiter over ``dict[(scope, user_id), deque[float]]``."""

    def __init__(self, settings: Settings) -> None:
        self._enabled = settings.rate_limit_enabled
        self._scopes: dict[str, tuple[int, int]] = {
            "search": parse_limit(settings.rate_limit_search),
            "request": parse_limit(settings.rate_limit_requests),
            "action": parse_limit(settings.rate_limit_actions),
        }
        self._hits: dict[tuple[str, int], deque[float]] = {}

    def enforce(
        self,
        scope: str,
        user_id: int,
        *,
        now: float | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        """Record a hit and raise ``RateLimitExceededError`` over the limit.

        A rejected request does not consume budget (its timestamp is popped
        back off). Expired entries are pruned on access to bound memory.
        """

        if not self._enabled:
            return

        limit, window = self._scopes[scope]

        if now is not None:
            current = now
        elif clock is not None:
            current = clock()
        else:
            current = time.monotonic()

        stale_keys = [
            k
            for k, d in self._hits.items()
            if not d or current - d[-1] > self._scopes[k[0]][1]
        ]
        for k in stale_keys:
            del self._hits[k]

        key = (scope, user_id)
        hits = self._hits.get(key)
        if hits is None:
            hits = deque()
            self._hits[key] = hits

        while hits and current - hits[0] > window:
            hits.popleft()

        hits.append(current)

        if len(hits) > limit:
            hits.pop()
            oldest = hits[0]
            retry_after = max(1, math.ceil(oldest + window - current))
            raise RateLimitExceededError(retry_after_seconds=retry_after)
