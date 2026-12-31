"""Edit debouncer gating progress-driven status card updates."""

import time

#: Map size above which stale entries are pruned on insert.
PRUNE_THRESHOLD = 64
#: Age (seconds since the last allowed edit) after which an entry is stale.
STALE_AFTER_SECONDS = 24 * 3600.0


class ProgressDebouncer:
    """Gates per-request card edits by time interval and percent delta.

    A sample is allowed when it is final, when no prior sample exists for
    the request, or when at least ``min_interval`` seconds elapsed since the
    last allowed edit AND the percent advanced by at least ``min_delta``.
    State is in-memory and lost on restart (harmless — the next sample
    re-primes it). Entries are dropped by :meth:`forget` on a request's
    terminal notification; as a safety net, entries not touched for
    :data:`STALE_AFTER_SECONDS` are pruned whenever the map grows past
    :data:`PRUNE_THRESHOLD`.
    """

    def __init__(self, min_interval: float, min_delta: int) -> None:
        self._min_interval = min_interval
        self._min_delta = min_delta
        self._state: dict[str, tuple[float, int]] = {}

    def should_edit(self, request_id: str, percent: int, final: bool) -> bool:
        """Return whether this progress sample may edit the card."""
        now = time.monotonic()
        last = self._state.get(request_id)
        if final or last is None:
            self._remember(request_id, now, percent)
            return True
        last_at, last_percent = last
        if (
            now - last_at >= self._min_interval
            and percent - last_percent >= self._min_delta
        ):
            self._remember(request_id, now, percent)
            return True
        return False

    def _remember(self, request_id: str, now: float, percent: int) -> None:
        """Store the allowed sample; prune stale entries once the map grows."""
        self._state[request_id] = (now, percent)
        if len(self._state) > PRUNE_THRESHOLD:
            cutoff = now - STALE_AFTER_SECONDS
            for key in [k for k, (at, _) in self._state.items() if at < cutoff]:
                del self._state[key]

    def __len__(self) -> int:
        return len(self._state)

    def forget(self, request_id: str) -> None:
        """Drop the debounce state (stream marked dead or request finished)."""
        self._state.pop(request_id, None)
