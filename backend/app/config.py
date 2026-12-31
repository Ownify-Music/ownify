"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Ownify backend.

    Values come from the container environment: ``backend/.env`` (loaded
    via ``env_file``) plus the shared secrets docker compose passes by name
    from the root ``.env``. A ``.env`` in the working directory is read as a
    fallback for local runs. Only what decides which extensions are
    loaded is read elsewhere (:mod:`app.extensions.folders`,
    :mod:`app.remote.directory`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        env_ignore_empty=True,
        populate_by_name=True,
    )

    # ─── Telegram ────────────────────────────────────────────────────────────
    # The bot token is read by the backend EXCLUSIVELY for Telegram initData
    # HMAC validation on the /api/v1/tma/* surface. Never logged.
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    # Comma-separated numeric Telegram user ids allowed to use the TMA API.
    telegram_allowed_user_ids: str = Field(
        default="", alias="TELEGRAM_ALLOWED_USER_IDS"
    )
    # Who runs the server; empty = the first allowed id.
    telegram_admin_user_ids: str = Field(default="", alias="TELEGRAM_ADMIN_USER_IDS")

    # ─── Interface ───────────────────────────────────────────────────────────
    # Interface language of a user whose Telegram reports none, or one Ownify
    # does not have. An unknown value fails at startup.
    interface_default_language: str = Field(
        default="en", alias="INTERFACE_DEFAULT_LANGUAGE"
    )

    # ─── Internal service mesh ───────────────────────────────────────────────
    backend_internal_token: str = Field(default="", alias="BACKEND_INTERNAL_TOKEN")
    tg_bot_host: str = Field(default="tg_bot", alias="TG_BOT_HOST")
    tg_bot_internal_port: int = Field(default=8081, alias="TG_BOT_INTERNAL_PORT")

    # ─── Navidrome ───────────────────────────────────────────────────────────
    navidrome_url: str = Field(default="http://navidrome:4533", alias="NAVIDROME_URL")
    navidrome_user: str = Field(default="", alias="NAVIDROME_USER")
    navidrome_password: str = Field(default="", alias="NAVIDROME_PASSWORD")
    navidrome_scan_trigger: bool = Field(default=True, alias="NAVIDROME_SCAN_TRIGGER")
    # everything that finishes within so many seconds shares one rescan
    navidrome_scan_window_seconds: float = Field(
        default=60.0, ge=0, alias="NAVIDROME_SCAN_WINDOW_SECONDS"
    )

    # ─── LLM ─────────────────────────────────────────────────────────────────
    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    llm_timeout_seconds: float = Field(default=120.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES")
    # Process-wide cap on in-flight LLM requests across every lyrics run.
    llm_max_concurrency: int = Field(default=4, ge=1, alias="LLM_MAX_CONCURRENCY")
    # Process-wide cap on LLM requests per UTC day (in memory, reset on
    # restart); covers every lyrics run, each with its own
    # LYRICS_MAX_LLM_CALLS budget. 0 disables the cap.
    llm_daily_call_limit: int = Field(default=1000, ge=0, alias="LLM_DAILY_CALL_LIMIT")

    # Dollars per million tokens, as the provider's price list says; without
    # both the use is counted in tokens only and the budget has no effect.
    llm_price_input: float | None = Field(default=None, ge=0, alias="LLM_PRICE_INPUT")
    llm_price_output: float | None = Field(default=None, ge=0, alias="LLM_PRICE_OUTPUT")
    # Dollars a day (in TZ), after which nothing is translated until the next
    # one; 0 = no budget.
    llm_daily_budget_usd: float = Field(default=0, ge=0, alias="LLM_DAILY_BUDGET_USD")
    # Remember accepted translations: the same lyrics, language, mode and model
    # do not ask the model twice.
    llm_cache_enabled: bool = Field(default=True, alias="LLM_CACHE_ENABLED")

    # LLM requests one module's container may make per UTC day, inside the
    # limit above. 0 = no limit of its own.
    extension_llm_daily_limit: int = Field(
        default=100, ge=0, alias="EXTENSION_LLM_DAILY_LIMIT"
    )

    # ─── Lyrics pipeline ─────────────────────────────────────────────────────
    lyrics_translation_enabled: bool = Field(
        default=True, alias="LYRICS_TRANSLATION_ENABLED"
    )
    # Lyrics language of users who chose none; empty = their interface language.
    lyrics_target_language: str = Field(default="", alias="LYRICS_TARGET_LANGUAGE")
    lyrics_mode: Literal["translated", "bilingual"] = Field(
        default="translated", alias="LYRICS_MODE"
    )
    lyrics_concurrency: int = Field(default=2, alias="LYRICS_CONCURRENCY")
    lyrics_providers: str = Field(default="", alias="LYRICS_PROVIDERS")
    lyrics_provider_timeout: int = Field(default=20, alias="LYRICS_PROVIDER_TIMEOUT")
    # Days found lyrics are remembered (a search that found nothing: one day).
    # 0 = every run searches.
    lyrics_cache_ttl_days: int = Field(default=30, ge=0, alias="LYRICS_CACHE_TTL_DAYS")
    lyrics_max_llm_calls: int = Field(default=50, alias="LYRICS_MAX_LLM_CALLS")
    # Master switch for source-language detection + the same-language skip:
    # false = no detection call, source_language stays NULL.
    lyrics_detect_language: bool = Field(default=True, alias="LYRICS_DETECT_LANGUAGE")
    # Backfilled-line ratio above which a translated synced track is flagged
    # translated_low_quality (the file is always written regardless).
    lyrics_low_quality_ratio: float = Field(
        default=0.3, alias="LYRICS_LOW_QUALITY_RATIO"
    )
    # Master switch for CJK romanization: embeds `Original (Romaji)` into
    # bilingual and untranslated lyric lines (zh via pypinyin, ja via cutlet,
    # ko via koroman). Romanized lines live in the very lyrics file the track
    # already owns — no sidecar transliteration file is created.
    lyrics_cjk_romanize: bool = Field(default=False, alias="LYRICS_CJK_ROMANIZE")
    # Max non-empty lines returned by the single-track lyrics preview. A track
    # never returns more than this many lines; the response flags truncation.
    lyrics_preview_max_lines: int = Field(default=5, alias="LYRICS_PREVIEW_MAX_LINES")

    # ─── Audio polish ────────────────────────────────────────────────────────
    # Master switch — false = no audio task is spawned at all.
    audio_polish_enabled: bool = Field(default=True, alias="AUDIO_POLISH_ENABLED")
    # ReplayGain 2.0 reference loudness (loudgain/rsgain-compatible).
    replaygain_reference_lufs: float = Field(
        default=-18.0, alias="REPLAYGAIN_REFERENCE_LUFS"
    )
    # false = analyze + persist to DB only, write no ReplayGain tags.
    replaygain_write_tags: bool = Field(default=True, alias="REPLAYGAIN_WRITE_TAGS")
    # The folder's cover inside the audio files: imported (files Ownify
    # imported) | all (also the albums a library scan registered) | none.
    cover_embed: Literal["imported", "all", "none"] = Field(
        default="imported", alias="COVER_EMBED"
    )
    # Per ffmpeg invocation wall-clock budget (track or album concat).
    ebur128_timeout_seconds: int = Field(default=300, alias="EBUR128_TIMEOUT_SECONDS")
    # Parallel track analyses within one album job (semaphore).
    audio_concurrency: int = Field(default=2, alias="AUDIO_CONCURRENCY")
    # silencedetect noise floor for edge-silence measurement.
    gapless_noise_floor_db: int = Field(default=-50, alias="GAPLESS_NOISE_FLOOR_DB")
    # Min silence duration to register as a gap, seconds.
    gapless_min_silence_s: float = Field(default=0.3, alias="GAPLESS_MIN_SILENCE_S")
    # Head/tail silence analysis window per track, seconds.
    gapless_edge_seconds: float = Field(default=5.0, alias="GAPLESS_EDGE_SECONDS")
    # Silence at an end of a track longer than this is offered for trimming,
    # seconds; 0 = never.
    silence_suggest_seconds: float = Field(
        default=5.0, ge=0, alias="SILENCE_SUGGEST_SECONDS"
    )
    # Fraction of seamless track boundaries for gapless_verified=1.
    gapless_continuous_ratio: float = Field(
        default=0.8, alias="GAPLESS_CONTINUOUS_RATIO"
    )

    # ─── Rate limiting ───────────────────────────────────────────────────────
    # Per-user sliding window protecting external accounts and API quotas
    # from burst abuse. Scope strings are "N/period" with period in
    # second|minute|hour|day; an invalid string fails at startup.
    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    rate_limit_search: str = Field(default="30/minute", alias="RATE_LIMIT_SEARCH")
    rate_limit_requests: str = Field(default="10/hour", alias="RATE_LIMIT_REQUESTS")
    rate_limit_actions: str = Field(default="20/minute", alias="RATE_LIMIT_ACTIONS")

    # ─── Limits per person ───────────────────────────────────────────────────
    # For everybody but the administrators; 0 = no limit. An administrator
    # may set others for one person. A day begins at midnight in TZ.
    user_max_requests_per_day: int = Field(
        default=0, ge=0, alias="USER_MAX_REQUESTS_PER_DAY"
    )
    user_max_active_requests: int = Field(
        default=0, ge=0, alias="USER_MAX_ACTIVE_REQUESTS"
    )
    user_max_llm_tokens_per_day: int = Field(
        default=0, ge=0, alias="USER_MAX_LLM_TOKENS_PER_DAY"
    )

    # ─── Storage / runtime ───────────────────────────────────────────────────
    music_dir: str = Field(default="/data/music", alias="MUSIC_DIR")
    database_path: str = Field(default="/data/backend/ownify.db", alias="DATABASE_PATH")
    # postgresql://user:password@host:5432/database; empty = the SQLite file above
    database_url: str = Field(default="", alias="DATABASE_URL")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    # json: everything that happens also goes to <data folder>/audit.jsonl
    log_format: Literal["text", "json"] = Field(default="text", alias="LOG_FORMAT")

    # ─── Startup recovery ────────────────────────────────────────────────────
    # Re-attach interrupted work on backend startup: lost lyrics jobs and dead
    # request tasks are re-spawned from the request rows. Set to false to skip
    # the recovery pass — useful during development when containers restart
    # constantly.
    recovery_enabled: bool = Field(default=True, alias="RECOVERY_ENABLED")

    # ─── Artists ─────────────────────────────────────────────────────────────
    # false = artist names are never sent to MusicBrainz, Wikipedia and
    # ListenBrainz; artist and track pages show the library only.
    artist_info_enabled: bool = Field(default=True, alias="ARTIST_INFO_ENABLED")
    # The data set of similar artists at ListenBrainz Labs.
    similar_artists_algorithm: str = Field(
        default="session_based_days_7500_session_300_contribution_5_threshold_10"
        "_limit_100_filter_True_skip_30",
        alias="SIMILAR_ARTISTS_ALGORITHM",
    )
    # The data set of similar tracks there.
    similar_tracks_algorithm: str = Field(
        default="session_based_days_7500_session_300_contribution_5_threshold_15"
        "_limit_50_skip_30",
        alias="SIMILAR_TRACKS_ALGORITHM",
    )
    # An e-mail or URL for the User-Agent of requests to those databases, which
    # their rules ask for; empty = the address of this project's repository.
    musicbrainz_contact: str = Field(default="", alias="MUSICBRAINZ_CONTACT")

    # ─── Library registration ────────────────────────────────────────────────
    # Folders of MUSIC_DIR that no request knows become requests of their own
    # (tracks from the tags). Scanned on start, every N hours (0 = only on
    # start and on demand: bot /scan, the Mini App button).
    library_scan_interval_hours: float = Field(
        default=24, ge=0, alias="LIBRARY_SCAN_INTERVAL_HOURS"
    )
    # A folder is registered only after nothing in it changed for this long.
    library_scan_settle_seconds: int = Field(
        default=120, ge=0, alias="LIBRARY_SCAN_SETTLE_SECONDS"
    )

    # ─── Import of an own archive ────────────────────────────────────────────
    # The inbox: files put here become albums of the library.
    import_dir: str = Field(default="/data/import", alias="IMPORT_DIR")
    # hardlink and copy leave the originals where they are, move does not.
    import_strategy: Literal["hardlink", "copy", "move"] = Field(
        default="hardlink", alias="IMPORT_STRATEGY"
    )
    # How often the inbox is looked at; 0 = only when somebody asks for it.
    import_watch_minutes: float = Field(default=10, ge=0, alias="IMPORT_WATCH_MINUTES")
    # Translate the lyrics of imported tracks at once instead of on demand.
    import_translate: bool = Field(default=False, alias="IMPORT_TRANSLATE")
    # Recordings nothing else names are recognised by their sound (acoustid.org);
    # empty = off. Lookups need the user key too from 2027 on.
    acoustid_api_key: str = Field(default="", alias="ACOUSTID_API_KEY")
    acoustid_user_key: str = Field(default="", alias="ACOUSTID_USER_KEY")
    # The optional services compose starts; ``files`` is the file manager.
    compose_profiles: str = Field(default="", alias="COMPOSE_PROFILES")

    # ─── Disk space ──────────────────────────────────────────────────────────
    # Below so much free space on the disk of the library its owner gets one
    # message; 0 = never.
    disk_free_warn_gb: float = Field(default=10, ge=0, alias="DISK_FREE_WARN_GB")

    # ─── Album of the week ───────────────────────────────────────────────────
    # The day an album of the library is proposed to everybody who has not
    # switched it off; none = to nobody.
    weekly_album_day: Literal[
        "mon", "tue", "wed", "thu", "fri", "sat", "sun", "none"
    ] = Field(default="fri", alias="WEEKLY_ALBUM_DAY")
    # The hour in the server's time zone.
    weekly_album_hour: int = Field(default=18, ge=0, le=23, alias="WEEKLY_ALBUM_HOUR")
    # An IANA time zone, "Europe/Moscow"; an unknown one means UTC.
    tz: str = Field(default="UTC", alias="TZ")

    # ─── Checks ──────────────────────────────────────────────────────────────
    # how often the services are looked at; the second failure in a row tells
    # the administrators. 0 = never
    health_check_interval_minutes: float = Field(
        default=5, ge=0, alias="HEALTH_CHECK_INTERVAL_MINUTES"
    )

    # ─── Backups ─────────────────────────────────────────────────────────────
    # Daily archive of the data tree (configs + databases). The UTC date in the
    # archive filename is the idempotency key — at most one archive per day no
    # matter how often the process restarts.
    backup_enabled: bool = Field(default=True, alias="BACKUP_ENABLED")
    # Root of the data tree to archive (the container view of ./data).
    data_dir: str = Field(default="/data", alias="DATA_DIR")
    # Archive destination (inside the data tree; never archived itself).
    backup_dir: str = Field(default="/data/backups", alias="BACKUP_DIR")
    # Daily backup time, HH:MM UTC (invalid values fall back to 00:00).
    backup_time_utc: str = Field(default="00:00", alias="BACKUP_TIME_UTC")
    # Keep the newest N archives; 0 = unlimited.
    backup_retention_count: int = Field(default=14, alias="BACKUP_RETENTION_COUNT")
    # every so many days the newest archive is read and its databases checked;
    # 0 = never
    backup_test_days: int = Field(default=7, ge=0, alias="BACKUP_TEST_DAYS")
    # Copies outside the house: a remote of rclone's configuration, for example
    # ``secret:ownify``; empty = none.
    offsite_remote: str = Field(default="", alias="OFFSITE_REMOTE")
    offsite_url: str = Field(default="http://rclone:5572", alias="OFFSITE_URL")
    offsite_password: str = Field(default="", alias="OFFSITE_PASSWORD")
    # how many archives stay there; 0 = all
    offsite_retention_count: int = Field(
        default=30, ge=0, alias="OFFSITE_RETENTION_COUNT"
    )

    # ─── TMA auth ────────────────────────────────────────────────────────────
    # Dev mode: accept the Telegram SDK's well-known mock initData hash
    # for browser development. NEVER enable in production (WARNING at startup).
    tma_dev_mode: bool = Field(default=False, alias="TMA_DEV_MODE")
    # Max age of the initData auth_date before rejection (24 h default).
    tma_initdata_max_age_seconds: int = Field(
        default=86400, alias="TMA_INITDATA_MAX_AGE_SECONDS"
    )

    # A device signed in outside Telegram that is not used for so many days is
    # signed out; 0 = never.
    device_idle_days: int = Field(default=90, ge=0, alias="DEVICE_IDLE_DAYS")

    @field_validator("weekly_album_day", mode="before")
    @classmethod
    def _any_case(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @property
    def files_enabled(self) -> bool:
        """Whether the file manager of the inbox runs."""
        return "files" in (name.strip() for name in self.compose_profiles.split(","))


def allowed_user_ids(settings: Settings) -> tuple[int, ...]:
    """``TELEGRAM_ALLOWED_USER_IDS`` in its order."""
    return _user_ids(settings.telegram_allowed_user_ids)


def admin_user_ids(settings: Settings) -> tuple[int, ...]:
    """``TELEGRAM_ADMIN_USER_IDS``; without it the first allowed id."""
    return _user_ids(settings.telegram_admin_user_ids) or allowed_user_ids(settings)[:1]


def _user_ids(raw: str) -> tuple[int, ...]:
    parts = (part.strip() for part in raw.split(","))
    return tuple(dict.fromkeys(int(part) for part in parts if part.isdigit()))


@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` instance (single read per process)."""
    return Settings()
