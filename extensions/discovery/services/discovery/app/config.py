"""Settings of the container, from its environment."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Compose passes them by name; there is no settings file."""

    model_config = SettingsConfigDict(
        extra="ignore", env_ignore_empty=True, populate_by_name=True
    )

    # shared with the backend (header X-Extension-Token); empty = every call
    # but /health is refused
    token: str = Field(default="", alias="EXTENSION_DISCOVERY_TOKEN")
    # where the backend is
    core_url: str = Field(default="http://backend:8000", alias="DISCOVERY_CORE_URL")
    log_level: str = Field(default="INFO", alias="DISCOVERY_LOG_LEVEL")
