"""Unit tests for the per-user sliding-window RateLimiter."""

from __future__ import annotations

from typing import Any

import pytest

from app.config import Settings
from app.core.errors import RateLimitExceededError
from app.core.rate_limiter import RateLimiter, parse_limit


def _settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "rate_limit_enabled": True,
        "rate_limit_search": "30/minute",
        "rate_limit_requests": "10/hour",
        "rate_limit_actions": "20/minute",
    }
    values.update(overrides)
    return Settings(**values)


class FakeClock:
    """Controllable monotonic clock for window-math tests."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


# ─── parse_limit ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("30/minute", (30, 60)),
        ("10/hour", (10, 3600)),
        ("5/second", (5, 1)),
        ("2/day", (2, 86400)),
    ],
)
def test_parse_limit_valid(spec: str, expected: tuple[int, int]) -> None:
    assert parse_limit(spec) == expected


@pytest.mark.parametrize(
    "spec",
    ["", "30", "30/", "/minute", "30/hourly", "abc/minute", "0/minute", "-1/hour"],
)
def test_parse_limit_invalid_raises_value_error(spec: str) -> None:
    with pytest.raises(ValueError, match="Invalid rate limit"):
        parse_limit(spec)


def test_invalid_scope_string_fails_at_construction() -> None:
    with pytest.raises(ValueError, match="RATE_LIMIT_SEARCH|Invalid rate limit"):
        RateLimiter(_settings(rate_limit_search="30/fortnight"))


# ─── window math ──────────────────────────────────────────────────────────────


def test_fourth_call_within_window_raises() -> None:
    limiter = RateLimiter(_settings(rate_limit_search="3/minute"))
    clock = FakeClock()

    limiter.enforce("search", 1, clock=clock)
    limiter.enforce("search", 1, clock=clock)
    limiter.enforce("search", 1, clock=clock)

    with pytest.raises(RateLimitExceededError) as exc_info:
        limiter.enforce("search", 1, clock=clock)
    # oldest hit is at t=1000, window=60 → retry after ≈ 60 seconds
    assert exc_info.value.retry_after_seconds == 60


def test_first_call_after_window_passes() -> None:
    limiter = RateLimiter(_settings(rate_limit_search="3/minute"))
    clock = FakeClock()

    for _ in range(3):
        limiter.enforce("search", 1, clock=clock)
    with pytest.raises(RateLimitExceededError):
        limiter.enforce("search", 1, clock=clock)

    clock.advance(61)
    limiter.enforce("search", 1, clock=clock)  # must not raise


def test_retry_after_is_window_remainder() -> None:
    limiter = RateLimiter(_settings(rate_limit_search="2/minute"))
    clock = FakeClock()

    limiter.enforce("search", 7, clock=clock)
    clock.advance(20)
    limiter.enforce("search", 7, clock=clock)
    with pytest.raises(RateLimitExceededError) as exc_info:
        limiter.enforce("search", 7, clock=clock)
    assert exc_info.value.retry_after_seconds == 40  # oldest at t=1000


def test_rejected_request_does_not_consume_budget() -> None:
    limiter = RateLimiter(_settings(rate_limit_search="2/minute"))
    clock = FakeClock()

    limiter.enforce("search", 1, clock=clock)
    limiter.enforce("search", 1, clock=clock)
    with pytest.raises(RateLimitExceededError):
        limiter.enforce("search", 1, clock=clock)

    clock.advance(40)  # oldest (t=1000) still in window → still limited
    with pytest.raises(RateLimitExceededError):
        limiter.enforce("search", 1, clock=clock)

    clock.advance(21)  # t=1061: both original hits out of window → allowed
    limiter.enforce("search", 1, clock=clock)


def test_users_are_isolated() -> None:
    limiter = RateLimiter(_settings(rate_limit_search="1/minute"))
    clock = FakeClock()

    limiter.enforce("search", 1, clock=clock)
    limiter.enforce("search", 2, clock=clock)  # different user — no raise


def test_scopes_are_isolated() -> None:
    limiter = RateLimiter(
        _settings(rate_limit_search="1/minute", rate_limit_requests="1/minute")
    )
    clock = FakeClock()

    limiter.enforce("search", 1, clock=clock)
    limiter.enforce("request", 1, clock=clock)  # search hits don't burn request


# ─── master switch ────────────────────────────────────────────────────────────


def test_disabled_limiter_is_a_no_op() -> None:
    limiter = RateLimiter(_settings(rate_limit_enabled=False))
    clock = FakeClock()

    for _ in range(100):
        limiter.enforce("search", 1, clock=clock)
        limiter.enforce("request", 1, clock=clock)

    assert limiter._hits == {}  # no state recorded
