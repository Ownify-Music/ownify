"""Application error hierarchy.

Ownify subclasses carry a human-readable ``message`` and optional structured
``details``. They map to HTTP responses (422/502) in the API layer; unknown
exceptions surface as 500.
"""

from __future__ import annotations

from typing import Any


class OwnifyError(Exception):
    """Base class for all Ownify domain errors."""

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class ResolutionError(OwnifyError):
    """A link or free-text query could not be resolved to album metadata.

    ``code`` is the problem code users are told by.
    """

    def __init__(self, message: str, details: Any = None, *, code: str) -> None:
        super().__init__(message, details)
        self.code = str(code)


class TranslationError(OwnifyError):
    """The LLM output failed validation after all retries."""


class ExternalServiceError(OwnifyError):
    """Generic upstream service failure."""


class AudioAnalysisError(OwnifyError):
    """An ffmpeg audio analysis step failed (timeout, exit code, parse)."""


class RateLimitExceededError(OwnifyError):
    """A per-user sliding window was exceeded.

    Carries ``retry_after_seconds`` — the number of seconds (rounded up)
    until the oldest in-window hit leaves the window and the next call
    would be accepted. Mapped to HTTP 429 with a ``Retry-After`` header.
    """

    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            f"Rate limit exceeded: retry after {retry_after_seconds} seconds"
        )


class TmaAuthError(OwnifyError):
    """Telegram initData validation failed.

    The ``message`` carries ONLY a short machine reason (``missing_fields``,
    ``invalid_signature``, ``expired``, ``bad_user_json``) — never the raw
    initData string (it contains user data) and never the bot token.
    Mapped to HTTP 401 in the API layer.
    """
