"""The services of the core, built once when the backend starts."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Mapping
from functools import partial
from pathlib import Path
from typing import Any

from starlette.datastructures import State

from app.access.admins import AdminNotice
from app.access.devices import Devices
from app.access.limits import Limits
from app.access.people import People
from app.artists.profile import ArtistService
from app.artists.similar_tracks import SimilarTracksService
from app.audio.audio_service import AudioService
from app.audio.cover_embedder import CoverEmbedder
from app.audio.ebur128 import Ebur128Analyzer
from app.audio.gapless import GaplessAnalyzer
from app.audio.replaygain import ReplayGainTagger
from app.config import Settings
from app.core.backup import BackupService
from app.core.backup_care import BackupCare
from app.core.event_stream import EventHub
from app.core.http_client import JournaledClient
from app.core.musicbrainz_client import MusicBrainzClient
from app.core.navidrome_client import NavidromeClient
from app.core.notification_gate import NotificationGate
from app.core.offsite import OffsiteCopies
from app.core.rate_limiter import RateLimiter
from app.core.task_manager import TaskManager
from app.core.tg_notifier import TgNotifier
from app.db import repository
from app.db.base import SessionFactory, engine
from app.db.copy_database import installed_locations
from app.db.statuses import active_statuses
from app.extensions import ExtensionRegistry
from app.extensions.registry import ServerSettingsContribution
from app.inbox.file_manager import FileManagerAccess
from app.inbox.filing import Filer
from app.inbox.polishing import Polisher
from app.inbox.recognition import SoundRecognizer
from app.inbox.service import Inbox
from app.library.album_quality import AlbumQualityIndex
from app.library.deletion import LibraryDeletion
from app.library.rescan import LibraryRescan
from app.library.scanner import LibraryScanner
from app.library.service import LibraryService
from app.library.statistics import LibraryStatistics
from app.library.storage import BACKUPS, Storage, StorageArea
from app.library.weekly_album import WeeklyAlbumService
from app.lyrics.glossary import Glossary
from app.lyrics.llm_client import LlmClient
from app.lyrics.lyrics_cache import LyricsCache
from app.lyrics.lyrics_editor import LyricsEditor
from app.lyrics.lyrics_provider import LyricsProvider
from app.lyrics.lyrics_service import LyricsService
from app.lyrics.translation_cache import TranslationCache
from app.lyrics.translator import LyricsTranslator
from app.pipeline.file_importer import FileImporter
from app.pipeline.recovery import StartupRecovery
from app.pipeline.request_pipeline import RequestPipeline
from app.remote.actions import ActionService
from app.remote.client import RemoteClient
from app.remote.directory import RemoteDirectory, configured_addresses
from app.remote.events import EventSender
from app.remote.llm import RemoteLlm
from app.remote.settings import RemoteSettings
from app.remote.targets import TargetResolver
from app.server_settings.core import CoreServerSettings
from app.server_settings.service import ServerSettings, SettingsGroup
from app.singalong.service import Singalong
from app.spending.estimate import Estimates
from app.spending.ledger import Ledger
from app.spending.usage import Usage
from app.trim.service import TrimService
from app.user_settings.service import UserSettingsService

logger = logging.getLogger(__name__)

_HTTP_TIMEOUT = 30.0


def _server_settings(state: State, settings: Settings) -> ServerSettings:
    """The settings administrators may change: the core's and the extensions'."""

    async def core_changed() -> None:
        state.lyrics_service.set_translation_enabled(
            settings.lyrics_translation_enabled
        )

    def hook(item: ServerSettingsContribution) -> Callable[[], Awaitable[None]] | None:
        changed = item.changed
        return None if changed is None else lambda: changed(state)

    return ServerSettings(
        SessionFactory,
        [
            SettingsGroup(CoreServerSettings, lambda: settings, core_changed),
            *(
                SettingsGroup(item.model, item.target, hook(item))
                for item in state.extensions.server_settings
            ),
        ],
    )


def _notifier_base_url(settings: Settings) -> str:
    """Build the tg_bot internal server base URL from settings."""
    return f"http://{settings.tg_bot_host}:{settings.tg_bot_internal_port}"


def _notifier(
    settings: Settings,
    extensions: ExtensionRegistry,
    user_settings: UserSettingsService,
    http_client: JournaledClient,
) -> tuple[TgNotifier, NotificationGate]:
    """The way to the bot, and what each message passes before it."""

    async def values_of(telegram_user_id: int) -> Mapping[str, Any]:
        return (await user_settings.effective(telegram_user_id)).values

    gate = NotificationGate(
        SessionFactory,
        values_of,
        settings.tz,
        preferences=extensions.notification_preferences,
        questions=extensions.question_notifications,
    )
    notifier = TgNotifier(
        _notifier_base_url(settings),
        settings.backend_internal_token,
        http_client=http_client,
        locale_of=user_settings.locale_of,
        gate=gate,
    )
    return notifier, gate


class CoreServices:
    """Builds the services and stores them on ``app.state``.

    A step may use what the steps before it have built.
    """

    def __init__(
        self, state: State, settings: Settings, extensions: ExtensionRegistry
    ) -> None:
        self.state = state
        self.settings = settings
        self.extensions = extensions

    async def build(self) -> None:
        await self._people()
        self._clients()
        self._lyrics()
        self._pipeline()
        self._remote()
        self._publish()
        self._library()
        self._files()
        self._import()
        self._events()

    async def _people(self) -> None:
        """Who may use the server, its settings, and what they spend."""
        self.people = People(self.settings, SessionFactory)
        await self.people.load()
        self.state.people = self.people
        # before anything is built from the settings
        server_settings = _server_settings(self.state, self.settings)
        await server_settings.load()
        self.server_settings = server_settings
        self.state.server_settings = server_settings

        self.ledger = Ledger(self.settings, SessionFactory)
        self.state.ledger = self.ledger
        await self.ledger.start()
        self.state.usage = Usage(self.ledger, SessionFactory, self.settings.tz)
        self.estimates = Estimates(self.settings, self.ledger, SessionFactory)
        self.state.estimates = self.estimates

        waiting = self.state.waiting_statuses
        self.limits = Limits(
            self.settings,
            self.people,
            SessionFactory,
            # one that waits for its user's answer is no work
            [
                s
                for s in active_statuses(self.state.request_statuses)
                if s not in waiting
            ],
            budget=self.ledger,
        )
        self.state.limits = self.limits

    def _clients(self) -> None:
        """The connections: HTTP, the library server, the bot and the modules."""
        self.http_client = JournaledClient(timeout=_HTTP_TIMEOUT)

        self.file_importer = FileImporter(self.settings)
        self.musicbrainz_client = MusicBrainzClient(
            self.http_client, self.settings.musicbrainz_contact
        )
        self.navidrome_client = NavidromeClient(
            self.settings.navidrome_url,
            self.settings.navidrome_user,
            self.settings.navidrome_password,
            http_client=self.http_client,
            scan_trigger_enabled=self.settings.navidrome_scan_trigger,
        )
        self.rescan = LibraryRescan(
            self.navidrome_client, self.settings.navidrome_scan_window_seconds
        )
        self.user_settings_service = UserSettingsService(
            SessionFactory, self.settings, self.extensions.user_settings
        )
        self.notifier, self.notification_gate = _notifier(
            self.settings, self.extensions, self.user_settings_service, self.http_client
        )
        self.tell_admins = AdminNotice(self.notifier, self.people)
        self.ledger.tell_admins = self.tell_admins
        self.library_service = LibraryService(
            self.navidrome_client, AlbumQualityIndex(SessionFactory)
        )

        self.task_manager = TaskManager()
        self.rate_limiter = RateLimiter(self.settings)
        self.devices = Devices(
            SessionFactory,
            self.people,
            self.settings.device_idle_days,
            self.notifier,
            self.task_manager,
        )
        self.state.devices = self.devices

        self.remote_client = RemoteClient(self.http_client)
        self.remote_directory = RemoteDirectory(
            self.remote_client, configured_addresses()
        )
        self.remote_events = EventSender(
            SessionFactory,
            self.remote_directory,
            self.remote_client,
            self.task_manager,
            self.settings.music_dir,
        )

    def _lyrics(self) -> None:
        """Finding and translating lyrics."""
        self.lyrics_cache = LyricsCache(
            SessionFactory, self.settings.lyrics_cache_ttl_days
        )
        self.translation_cache = TranslationCache(
            SessionFactory, enabled=self.settings.llm_cache_enabled
        )
        self.lyrics_provider = LyricsProvider(
            self.settings,
            sources=self.extensions.lyrics_sources,
            cache=self.lyrics_cache,
        )
        self.llm_client = LlmClient(
            self.settings.llm_base_url,
            self.settings.llm_api_key,
            self.settings.llm_model,
            http_client=self.http_client,
            max_retries=self.settings.llm_max_retries,
            max_concurrency=self.settings.llm_max_concurrency,
            daily_call_limit=self.settings.llm_daily_call_limit,
            ledger=self.ledger,
        )
        translator = LyricsTranslator(
            self.llm_client,
            self.settings.llm_model,
            max_retries=self.settings.llm_max_retries,
            timeout_seconds=self.settings.llm_timeout_seconds,
            cjk_romanize=self.settings.lyrics_cjk_romanize,
            cache=self.translation_cache,
        )
        self.artist_service = ArtistService(
            self.settings,
            SessionFactory,
            self.http_client,
            self.musicbrainz_client,
            self.navidrome_client,
        )
        self.similar_tracks = SimilarTracksService(
            SessionFactory,
            self.artist_service.api,
            self.musicbrainz_client,
            self.artist_service.identifier,
            algorithm=self.settings.similar_tracks_algorithm,
            enabled=self.settings.artist_info_enabled,
        )
        self.glossary = Glossary(SessionFactory, Path(self.settings.music_dir))
        self.lyrics_service = LyricsService(
            session_factory=SessionFactory,
            lyrics_provider=self.lyrics_provider,
            translator=translator,
            rescan=self.rescan,
            notifier=self.notifier,
            translation_enabled=self.settings.lyrics_translation_enabled,
            target_language=self.settings.lyrics_target_language or "en",
            mode=self.settings.lyrics_mode,
            concurrency=self.settings.lyrics_concurrency,
            scan_trigger=self.settings.navidrome_scan_trigger,
            max_llm_calls=self.settings.lyrics_max_llm_calls,
            detect_language_enabled=self.settings.lyrics_detect_language,
            low_quality_ratio=self.settings.lyrics_low_quality_ratio,
            cjk_romanize=self.settings.lyrics_cjk_romanize,
            user_settings=self.user_settings_service,
            track_lister=self.extensions.track_lister,
            lyrics_sources=self.extensions.lyrics_sources,
            completed_fields=[
                item.fields
                for item in self.extensions.notification_fields
                if item.notification_type == "lyrics_completed"
            ],
            artist_known=self.artist_service.has_page,
            estimate=self.estimates.for_payload,
            events=self.remote_events,
            glossary=self.glossary,
            limits=self.limits,
        )

    def _pipeline(self) -> None:
        """What happens with the files of a request."""
        self.gapless_analyzer = GaplessAnalyzer(self.settings)
        self.audio_service = AudioService(
            session_factory=SessionFactory,
            repository_module=repository,
            analyzer=Ebur128Analyzer(self.settings),
            tagger=ReplayGainTagger(self.settings),
            gapless=self.gapless_analyzer,
            rescan=self.rescan,
            settings=self.settings,
            covers=CoverEmbedder(self.settings),
        )
        self.request_pipeline = RequestPipeline(
            SessionFactory,
            notifier=self.notifier,
            task_manager=self.task_manager,
            lyrics_service=self.lyrics_service,
            audio_service=self.audio_service,
            retry_types=self.extensions.retry_handlers,
            artists=self.artist_service,
            events=self.remote_events,
        )
        self.library_scanner = LibraryScanner(
            SessionFactory, self.settings, self.request_pipeline, self.notifier
        )
        self.backup_service = BackupService(
            self.settings,
            engine,
            excluded=self.extensions.backup_exclusions,
            locations=installed_locations(),
        )
        self.recovery = StartupRecovery(
            session_factory=SessionFactory,
            repository_module=repository,
            task_manager=self.task_manager,
            lyrics_service=self.lyrics_service,
            settings=self.settings,
            audio_service=self.audio_service,
        )

    def _remote(self) -> None:
        """What the modules' containers may ask for."""
        self.remote_actions = ActionService(
            SessionFactory,
            self.remote_directory,
            self.remote_client,
            TargetResolver(
                SessionFactory, self.library_service, self.settings.music_dir
            ),
            self.notifier,
            locale_of=self.user_settings_service.locale_of,
            settings_of=RemoteSettings(SessionFactory).values,
        )
        self.state.remote_directory = self.remote_directory
        self.state.remote_events = self.remote_events
        self.state.remote_llm = RemoteLlm(self.llm_client, self.settings)
        self.state.remote_actions = self.remote_actions

    def _publish(self) -> None:
        """Give the routes and the extensions what they look for."""
        self.state.http_client = self.http_client
        self.state.session_factory = SessionFactory
        self.state.file_importer = self.file_importer
        self.state.lyrics_provider = self.lyrics_provider
        self.state.caches = {
            "lyrics": self.lyrics_cache,
            "translations": self.translation_cache,
        }
        self.state.navidrome_client = self.navidrome_client
        self.state.library_rescan = self.rescan
        self.state.musicbrainz_client = self.musicbrainz_client
        self.state.artist_service = self.artist_service
        self.state.similar_tracks = self.similar_tracks
        self.state.library_service = self.library_service
        self.state.tg_notifier = self.notifier
        self.state.task_manager = self.task_manager
        self.state.rate_limiter = self.rate_limiter
        self.state.lyrics_service = self.lyrics_service
        self.state.audio_service = self.audio_service
        self.state.request_pipeline = self.request_pipeline
        self.state.library_scanner = self.library_scanner
        self.state.user_settings_service = self.user_settings_service
        self.state.backup_service = self.backup_service

    def _library(self) -> None:
        """What the library holds, and the room it takes."""
        self.weekly_album_service = WeeklyAlbumService(
            self.settings,
            SessionFactory,
            self.navidrome_client,
            self.library_service,
            self.notifier,
            self.user_settings_service,
            people=self.people,
        )
        self.state.weekly_album_service = self.weekly_album_service
        self.library_statistics = LibraryStatistics(
            self.library_service, SessionFactory, Path(self.settings.music_dir)
        )
        self.state.library_statistics = self.library_statistics
        self.storage = Storage(
            Path(self.settings.music_dir),
            Path(self.settings.data_dir),
            [
                StorageArea(BACKUPS, [Path(self.settings.backup_dir)]),
                StorageArea("import", [Path(self.settings.import_dir)]),
                *self.extensions.storage_areas_for(self.state),
            ],
            warn_below_gb=self.settings.disk_free_warn_gb,
        )
        self.state.storage = self.storage
        self.state.glossary = self.glossary
        self.state.lyrics_editor = LyricsEditor(
            SessionFactory, Path(self.settings.music_dir), self.task_manager
        )

    def _files(self) -> None:
        """What changes the files of the library."""
        self.state.library_deletion = LibraryDeletion(
            self.library_service,
            SessionFactory,
            Path(self.settings.music_dir),
            self.rescan,
            self.task_manager,
            is_admin=self.people.is_admin,
            hooks=[
                partial(hook, self.state) for hook in self.extensions.deletion_hooks
            ],
            on_deleted=self.files_changed,
        )
        self.trims = TrimService(
            SessionFactory,
            self.settings,
            self.gapless_analyzer,
            self.audio_service,
            self.task_manager,
            self.rescan,
            self.notifier,
            is_admin=self.people.is_admin,
            on_changed=self.files_changed,
        )
        self.audio_service.on_analyzed = self.trims.after_analysis
        self.state.trim_service = self.trims
        self.state.singalong = Singalong(
            SessionFactory,
            Path(self.settings.music_dir),
            self.lyrics_service,
            self.rescan,
            is_admin=self.people.is_admin,
            on_changed=self.files_changed,
        )

    def files_changed(self) -> None:
        """What is counted from the files is counted again."""
        self.library_statistics.refresh()
        self.storage.refresh()

    def _import(self) -> None:
        """Files a user brings, and the copies of the data."""
        self.inbox = Inbox(
            SessionFactory,
            self.settings,
            self.library_scanner,
            Filer(SessionFactory, self.request_pipeline, Path(self.settings.music_dir)),
            Polisher(SessionFactory, self.request_pipeline, self.task_manager),
            self.rescan,
            self.notifier,
            SoundRecognizer(
                self.http_client,
                self.musicbrainz_client,
                self.settings.acoustid_api_key,
                self.settings.acoustid_user_key,
            ),
            on_changed=self.files_changed,
        )
        self.state.inbox = self.inbox
        self.state.file_manager_access = FileManagerAccess(
            self.settings.backend_internal_token, self.people.is_admin
        )
        self.backup_care = BackupCare(
            self.settings,
            self.backup_service,
            OffsiteCopies(self.settings, self.http_client),
            SessionFactory,
        )
        self.state.backup_care = self.backup_care

    def _events(self) -> None:
        """Tell the open pages and programs what changes."""
        hub = EventHub(self.people, self.state.waiting_statuses)
        self.notifier.on_message = hub.message_sent
        self.rescan.on_scanned = hub.library_changed
        self.user_settings_service.on_changed = hub.settings_changed
        self.server_settings.on_changed = hub.settings_changed
        self.remote_actions.on_changed = hub.job_changed
        self.people.on_removed = hub.end_person
        self.devices.on_ended = hub.end_device
        self.events = hub
        self.state.event_hub = hub
