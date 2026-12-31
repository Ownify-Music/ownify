"""Application configuration for the Ownify Telegram bot."""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """The bot's configuration.

    Docker compose loads ``tg_bot/.env`` via ``env_file`` and passes the shared
    values of the root ``.env`` by name; a ``.env`` in the working directory is
    a fallback for local runs.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    telegram_bot_token: str = Field(default="", validation_alias="TELEGRAM_BOT_TOKEN")
    telegram_allowed_user_ids: Annotated[list[int], NoDecode] = Field(
        default_factory=list,
        validation_alias="TELEGRAM_ALLOWED_USER_IDS",
    )
    backend_host: str = Field(default="backend", validation_alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, validation_alias="BACKEND_PORT")
    backend_internal_token: str = Field(
        default="", validation_alias="BACKEND_INTERNAL_TOKEN"
    )
    tg_bot_internal_port: int = Field(
        default=8081, validation_alias="TG_BOT_INTERNAL_PORT"
    )
    progress_edit_min_interval: float = Field(
        default=5.0, validation_alias="PROGRESS_EDIT_MIN_INTERVAL"
    )
    progress_edit_min_delta: int = Field(
        default=5, validation_alias="PROGRESS_EDIT_MIN_DELTA"
    )
    mini_app_url: str = Field(default="", validation_alias="MINI_APP_URL")
    telegram_proxy: str = Field(default="", validation_alias="TELEGRAM_PROXY")
    # empty: Telegram's own server
    telegram_api_url: str = Field(default="", validation_alias="TELEGRAM_API_URL")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")

    @field_validator("telegram_allowed_user_ids", mode="before")
    @classmethod
    def _parse_allowed_user_ids(cls, value: object) -> list[int] | object:
        if value in (None, ""):
            return []
        if isinstance(value, str):
            return [int(part.strip()) for part in value.split(",") if part.strip()]
        return value

    @property
    def backend_base_url(self) -> str:
        """Base URL of the backend REST API inside the Docker network."""
        return f"http://{self.backend_host}:{self.backend_port}"


@lru_cache
def get_settings() -> Settings:
    """Return a cached `Settings` instance."""
    return Settings()
