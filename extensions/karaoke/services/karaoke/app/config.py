"""Settings of the container, from its environment."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Compose passes them by name; there is no settings file."""

    model_config = SettingsConfigDict(
        extra="ignore", env_ignore_empty=True, populate_by_name=True
    )

    # shared with the backend (header X-Extension-Token); empty = every call
    # but /health is refused
    token: str = Field(default="", alias="EXTENSION_KARAOKE_TOKEN")
    # where the backend is
    core_url: str = Field(default="http://backend:8000", alias="KARAOKE_CORE_URL")
    log_level: str = Field(default="INFO", alias="KARAOKE_LOG_LEVEL")
    # processors a job may keep busy; 0 = half of them
    threads: int = Field(default=0, ge=0, alias="KARAOKE_THREADS")
    # a folder on the web with the files of app.models; empty = where they
    # were published
    models_url: str = Field(default="", alias="KARAOKE_MODELS_URL")
    # the volume of the models is there
    models_dir: Path = Path("/models")

    def processors(self) -> int:
        """How many threads a model computes with."""
        try:
            available = len(os.sched_getaffinity(0))
        except AttributeError:
            available = os.cpu_count() or 1
        return min(self.threads, available) or max(1, available // 2)
