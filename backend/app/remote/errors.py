"""Why an action of a container cannot be started."""

from __future__ import annotations


class ActionError(Exception):
    """A refusal with a problem code; ``detail`` is English, for the logs."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
