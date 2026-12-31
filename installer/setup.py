"""What the parts of the wizard share."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from installer.compose import Compose
from installer.project import Project
from installer.terminal import Terminal
from installer.web import Web


@dataclass
class Setup:
    """One run of the wizard."""

    terminal: Terminal
    project: Project
    compose: Compose
    web: Callable[..., Web] = Web
    # what the user has to do afterwards, said at the end
    left_to_do: list[str] = field(default_factory=list)
