"""What extensions contribute to the backend, collected before the app starts.

Each ``add_*`` / ``set_*`` method records one contribution of the extension
being registered (:meth:`ExtensionRegistry.begin` names it), so every error
says which extension caused it. The core reads the collected attributes while
it builds the application; the registry itself never runs anything.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any, TypeVar

from fastapi import APIRouter
from pydantic import BaseModel
from pydantic_settings import BaseSettings

from app.checks.board import Check
from app.core.notification_gate import CORE_PREFERENCES, NotificationPreference
from app.core.problems import core_problem_codes
from app.library.storage import StorageArea

SettingsT = TypeVar("SettingsT", bound=BaseSettings)

# ``state`` is the application state (``app.state``) with every core service
StateHook = Callable[[Any], Awaitable[None]]
TaskFactory = Callable[[Any], Awaitable[None]]
HealthCheck = Callable[[Any], Awaitable[bool]]
# ``(state, request, card)``: repeats the failed request, returns the new id
RetryHandler = Callable[[Any, Any, "RetryCard"], Awaitable[str]]
# ``(session, rows)``: the extension's fields of each stored request, by its id
RequestViewLoader = Callable[
    [Any, Sequence[Any]], Awaitable[Mapping[str, Mapping[str, Any]]]
]
# (state, the deletion): see add_deletion_hook
DeletionHook = Callable[[Any, Any], Awaitable[None]]
BeforeMigrations = Callable[[Any, str], Awaitable[Any]]
# ``request`` is the stored request row; the fields join a notification payload
NotificationFields = Callable[[Any], Mapping[str, Any]]


class ExtensionError(RuntimeError):
    """An extension could not be loaded or contributed something invalid."""


@dataclass(frozen=True)
class StorageContribution:
    """An area of the disk an extension accounts for: see add_storage_area."""

    name: str
    folders: Callable[[Any], Iterable[Path]]
    keep_seconds: Callable[[Any], Awaitable[float | None]] | None = None


@dataclass(frozen=True)
class RetryCard:
    """The bot message that shows the repeated request (none: a new message)."""

    telegram_chat_id: int | None = None
    telegram_message_id: int | None = None
    # whose the new request is; none: of the same person
    telegram_user_id: int | None = None


@dataclass(frozen=True)
class RouterContribution:
    owner: str
    router: APIRouter
    prefix: str


@dataclass(frozen=True)
class RequestViewContribution:
    """An extension's fields of the request responses.

    ``build(request)`` returns them for a stored request row; ``schemas``
    maps the name of a response schema (``RequestDetailResponse``,
    ``RequestListItem``, ``TmaRequestDetailResponse``, ``TmaQueueItem``,
    ``TmaHistoryItem``) to the model of the fields that response carries.
    ``load(session, rows)`` reads the fields a row alone does not have, for
    all rows of a response at once: ``{request id: fields}``.
    """

    owner: str
    build: Callable[[Any], Mapping[str, Any]]
    schemas: Mapping[str, type[BaseModel]]
    load: RequestViewLoader | None = None


@dataclass(frozen=True)
class UserSettingsContribution:
    """An extension's per-user settings.

    The fields of ``model`` are the settings (each optional, ``None`` = the
    default) with their validation; ``defaults()`` returns each one's server
    default. The core stores the values, serves them with its own settings
    and documents the fields in the settings request bodies.
    """

    owner: str
    model: type[BaseModel]
    defaults: Callable[[], Mapping[str, Any]]

    @property
    def keys(self) -> tuple[str, ...]:
        """The names of the settings."""
        return tuple(self.model.model_fields)

    def schema_view(self) -> RequestViewContribution:
        """The settings as fields of the settings request bodies (API docs)."""
        return RequestViewContribution(
            self.owner,
            lambda _row: {},
            {"SettingsPatch": self.model, "TmaSettingsPatch": self.model},
        )


@dataclass(frozen=True)
class ServerSettingsContribution:
    """Settings of an extension that administrators change for everybody."""

    owner: str
    model: type[BaseModel]
    target: Callable[[], Any]
    changed: StateHook | None = None


@dataclass(frozen=True)
class StatusContribution:
    owner: str
    statuses: tuple[str, ...]
    before: str
    # those of the statuses that wait for the user's answer
    waiting: tuple[str, ...] = ()


@dataclass(frozen=True)
class TaskContribution:
    owner: str
    name: str
    factory: TaskFactory
    supervisor: bool


@dataclass(frozen=True)
class MigrationContribution:
    owner: str
    path: Path
    branch: str


@dataclass(frozen=True)
class ContractOperation:
    """A route another service or program relies on."""

    owner: str
    method: str
    path: str


@dataclass(frozen=True)
class NotificationFieldsContribution:
    owner: str
    notification_type: str
    fields: NotificationFields


@dataclass(frozen=True)
class ChecksContribution:
    """The checks of one extension."""

    owner: str
    checks: Callable[[Any], Sequence[Check]]


@dataclass(frozen=True)
class HealthContribution:
    owner: str
    name: str
    check: HealthCheck


class ExtensionRegistry:
    """Contributions of every loaded extension, in loading order."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self.routers: list[RouterContribution] = []
        self.settings_models: list[type[BaseSettings]] = []
        self.statuses: list[StatusContribution] = []
        self.retry_handlers: dict[str, RetryHandler] = {}
        self.tasks: list[TaskContribution] = []
        self.startup_hooks: list[StateHook] = []
        self.shutdown_hooks: list[StateHook] = []
        self.recovery_handlers: list[StateHook] = []
        self.migrations: list[MigrationContribution] = []
        self.before_migrations: list[BeforeMigrations] = []
        self.track_lister: Any = None
        self.lyrics_sources: list[Any] = []
        self.problem_codes: dict[str, dict[str, tuple[str, ...]]] = {}
        self.notification_schemas: list[Path] = []
        self.bot_operations: list[ContractOperation] = []
        self.client_operations: list[ContractOperation] = []
        self.notification_fields: list[NotificationFieldsContribution] = []
        self.notification_preferences: list[NotificationPreference] = []
        self.question_notifications: set[str] = set()
        self.request_views: list[RequestViewContribution] = []
        self.user_settings: list[UserSettingsContribution] = []
        self.server_settings: list[ServerSettingsContribution] = []
        self.health_checks: list[HealthContribution] = []
        self.checks: list[ChecksContribution] = []
        self.backup_exclusions: list[str] = []
        self.deletion_hooks: list[DeletionHook] = []
        self.storage_areas: list[StorageContribution] = []
        self._owners: dict[str, str] = {}
        self._settings: dict[type[BaseSettings], BaseSettings] = {}
        self._current = ""

    def begin(self, name: str) -> None:
        """Start recording the contributions of the extension ``name``."""
        if name in self.names:
            raise ExtensionError(f"extension {name!r} is registered twice")
        self.names.append(name)
        self._current = name

    # --- API -------------------------------------------------------------

    def add_router(self, router: APIRouter, prefix: str = "") -> None:
        """Include ``router`` in the application under ``prefix``."""
        self.routers.append(RouterContribution(self._current, router, prefix))

    def add_request_view(
        self,
        builder: Callable[[Any], Mapping[str, Any]],
        schemas: Mapping[str, type[BaseModel]],
        load: RequestViewLoader | None = None,
    ) -> None:
        """Add fields to the request responses (internal and TMA).

        ``builder(request)`` gets the stored request row and returns the
        extension's fields; ``schemas`` names the responses that carry them
        and the model of each one's fields, which the API documents and the
        bot's contract declare (:class:`RequestViewContribution`). Fields
        that take a query come from ``load(session, requests)``, called once
        per response.
        """
        for name, model in schemas.items():
            if not (isinstance(model, type) and issubclass(model, BaseModel)):
                raise ExtensionError(
                    f"the request view fields of {name!r} are not a pydantic model"
                )
        self.request_views.append(
            RequestViewContribution(self._current, builder, dict(schemas), load)
        )

    def add_user_settings(
        self, model: type[BaseModel], defaults: Callable[[], Mapping[str, Any]]
    ) -> None:
        """Per-user settings of the extension (bot ``/settings``, Mini App).

        ``model``'s fields are the settings — optional, with their
        validation; ``defaults()`` gives each one's server default. The core
        stores the values next to its own settings
        (:class:`UserSettingsContribution`).
        """
        if not (isinstance(model, type) and issubclass(model, BaseModel)):
            raise ExtensionError(
                f"extension {self._current!r}: user settings must be a pydantic model"
            )
        known = {key for item in self.user_settings for key in item.keys}
        for key in model.model_fields:
            if key in known:
                raise ExtensionError(f"user setting {key!r} is added twice")
        self.user_settings.append(
            UserSettingsContribution(self._current, model, defaults)
        )

    def add_server_settings(
        self,
        model: type[BaseModel],
        target: Callable[[], Any],
        changed: StateHook | None = None,
    ) -> None:
        """Settings of the extension an administrator may change.

        ``model``'s fields are the settings — optional, with their
        validation; ``target()`` is the settings object with fields of the
        same names, which holds the value of ``.env`` first and a changed one
        after. Whoever reads that object sees a change at once; ``changed``
        is awaited with ``app.state`` for those that keep a copy.
        """
        if not (isinstance(model, type) and issubclass(model, BaseModel)):
            raise ExtensionError(
                f"extension {self._current!r}: server settings must be a pydantic model"
            )
        known = {
            key for item in self.server_settings for key in item.model.model_fields
        }
        for key in model.model_fields:
            if key in known:
                raise ExtensionError(f"server setting {key!r} is added twice")
        self.server_settings.append(
            ServerSettingsContribution(self._current, model, target, changed)
        )

    # --- settings --------------------------------------------------------

    def add_settings(self, model: type[BaseSettings]) -> None:
        """Declare a settings model read from the backend's environment."""
        if not (isinstance(model, type) and issubclass(model, BaseSettings)):
            raise ExtensionError(
                f"extension {self._current!r}: settings must be a BaseSettings class"
            )
        if model not in self.settings_models:
            self.settings_models.append(model)

    def settings(self, model: type[SettingsT]) -> SettingsT:
        """The one instance of a declared settings model."""
        if model not in self.settings_models:
            raise ExtensionError(f"settings model {model.__name__} is not declared")
        if model not in self._settings:
            self._settings[model] = model()
        return self._settings[model]  # type: ignore[return-value]

    def load_settings(self) -> None:
        """Read every declared settings model now, so a bad value stops the start."""
        for model in self.settings_models:
            self.settings(model)

    # --- requests --------------------------------------------------------

    def add_statuses(
        self,
        statuses: Sequence[str],
        before: str = "importing",
        waiting: Sequence[str] = (),
    ) -> None:
        """Insert request statuses before the core status ``before``.

        ``waiting`` names those of them in which a request waits for the
        user's answer: the queue always lists such a request.
        """
        unknown = [status for status in waiting if status not in statuses]
        if unknown:
            raise ExtensionError(
                f"extension {self._current!r}: {unknown[0]!r} is not one of its statuses"
            )
        self.statuses.append(
            StatusContribution(self._current, tuple(statuses), before, tuple(waiting))
        )

    def add_retry_handler(
        self, source_types: Iterable[str], handler: RetryHandler
    ) -> None:
        """Repeat a failed request of ``source_types`` that brought no files.

        ``handler(state, request, card)`` gets the stored request row, creates
        and starts a new request from the same input, shown on ``card``, and
        returns its id. The core has already checked the owner, the state and
        that the same input is not under way.
        """
        for source_type in source_types:
            if source_type in self.retry_handlers:
                raise ExtensionError(
                    f"a retry handler for {source_type!r} is added twice"
                )
            self.retry_handlers[source_type] = handler

    # --- background work -------------------------------------------------

    def add_task(
        self, name: str, factory: TaskFactory, supervisor: bool = True
    ) -> None:
        """A background task started with the application: ``factory(state)``.

        ``name`` is ``<prefix>:<what>``; a supervisor never holds a worker slot.
        """
        if ":" not in name:
            raise ExtensionError(f"task name {name!r} must look like 'prefix:name'")
        if any(task.name == name for task in self.tasks):
            raise ExtensionError(f"task {name!r} is added twice")
        self.tasks.append(TaskContribution(self._current, name, factory, supervisor))

    def add_startup(self, hook: StateHook) -> None:
        """Run ``hook(state)`` once the core services exist, before the tasks."""
        self.startup_hooks.append(hook)

    def add_shutdown(self, hook: StateHook) -> None:
        """Run ``hook(state)`` when the application stops."""
        self.shutdown_hooks.append(hook)

    def add_recovery(self, handler: StateHook) -> None:
        """Resume the extension's unfinished work after a restart."""
        self.recovery_handlers.append(handler)

    # --- database --------------------------------------------------------

    def add_migrations(self, path: Path | str, branch: str) -> None:
        """An Alembic version location with its own branch label."""
        self.migrations.append(MigrationContribution(self._current, Path(path), branch))

    def add_before_migrations(self, hook: BeforeMigrations) -> None:
        """Run ``hook(engine, database_path)`` before the migrations."""
        self.before_migrations.append(hook)

    # --- lyrics ----------------------------------------------------------

    def set_track_lister(self, lister: Any) -> None:
        """Lists a request's tracks when its files alone do not say it."""
        self._claim("track lister")
        self.track_lister = lister

    def add_lyrics_source(self, source: Any) -> None:
        """A lyrics source tried before the core providers."""
        self.lyrics_sources.append(source)

    # --- contracts -------------------------------------------------------

    def add_problem_codes(self, codes: Mapping[str, Sequence[str]]) -> None:
        """Problem codes of the extension: ``{code: names of its params}``.

        Raise ``ProblemError`` with them or fail a request with them; the
        clients show ``<extension>-problem-<code>`` of its catalogs.
        """
        known = set(core_problem_codes()).union(*self.problem_codes.values())
        for code in codes:
            if code in known:
                raise ExtensionError(f"problem code {str(code)!r} is added twice")
        self.problem_codes.setdefault(self._current, {}).update(
            {str(code): tuple(params) for code, params in codes.items()}
        )

    def add_notifications(self, schema_path: Path | str) -> None:
        """A fragment of the notification contract."""
        self.notification_schemas.append(Path(schema_path))

    def add_notification_fields(
        self, notification_type: str, fields: NotificationFields
    ) -> None:
        """Fields the core adds to its own notification ``notification_type``.

        ``fields(request)`` gets the stored request row and returns the
        extension's part of the payload; its contract fragment declares them.
        """
        self.notification_fields.append(
            NotificationFieldsContribution(self._current, notification_type, fields)
        )

    def add_notification_preference(
        self, setting: str, types: Iterable[str], *, samples: bool = False
    ) -> None:
        """Notification types a person switches off with the setting ``setting``.

        It is a setting of the core (``notify_lyrics``, ``notify_scans``) or
        one of :meth:`add_user_settings`; the default is on. Switched off, the
        types come only as a change of the request's card, and with
        ``samples`` — samples of a stream — only the one marked ``final`` does.
        """
        preference = NotificationPreference(setting, frozenset(types), samples)
        for known in (*CORE_PREFERENCES, *self.notification_preferences):
            if twice := known.types & preference.types:
                raise ExtensionError(
                    f"notification type {min(twice)!r} has a preference already"
                )
        self.notification_preferences.append(preference)

    def add_question_notifications(self, types: Iterable[str]) -> None:
        """Types that ask the user something: they come in quiet hours too."""
        self.question_notifications.update(types)

    def add_bot_operations(self, operations: Iterable[tuple[str, str]]) -> None:
        """Internal API operations the bot calls: ``(method, path)`` pairs.

        They make the extension's fragment of the bot's contract.
        """
        self._add_operations("bot", self.bot_operations, operations)

    def add_client_operations(self, operations: Iterable[tuple[str, str]]) -> None:
        """Routes below ``/api/v1/tma`` that programs may use: ``(method, path)``.

        They make the extension's ``contracts/client-api.json``. Within one
        major version of Ownify what it holds only grows.
        """
        self._add_operations("client", self.client_operations, operations)

    def _add_operations(
        self,
        whose: str,
        known: list[ContractOperation],
        operations: Iterable[tuple[str, str]],
    ) -> None:
        for method, path in operations:
            operation = ContractOperation(self._current, method.lower(), path)
            if any((op.method, op.path) == (method.lower(), path) for op in known):
                raise ExtensionError(
                    f"{whose} operation {method.upper()} {path} is added twice"
                )
            known.append(operation)

    # --- operations ------------------------------------------------------

    def add_health(self, name: str, check: HealthCheck) -> None:
        """A component of ``/health``: ``check(state)`` answers reachable or not."""
        if any(item.name == name for item in self.health_checks):
            raise ExtensionError(f"health component {name!r} is added twice")
        self.health_checks.append(HealthContribution(self._current, name, check))

    def add_checks(self, checks: Callable[[Any], Sequence[Check]]) -> None:
        """Rows of the configuration check: ``checks(state)`` lists them now.

        Their texts are ``<module>-check-<name>`` unless a check has a label.
        """
        self.checks.append(ChecksContribution(self._current, checks))

    def add_backup_exclusions(self, names: Iterable[str]) -> None:
        """Top-level folders of the data tree the daily backup leaves out.

        The backup archives every top-level entry of the data folder but the
        library and the archives themselves; bulk data an extension keeps
        there (caches, work folders) is named here.
        """
        self.backup_exclusions.extend(names)

    def add_deletion_hook(self, hook: DeletionHook) -> None:
        """Run ``hook(state, deletion)`` before files leave the library.

        ``deletion.request_ids`` are the requests that have the files,
        ``deletion.paths`` the files. A hook that fails stops nothing.
        """
        self.deletion_hooks.append(hook)

    def add_storage_area(
        self,
        name: str,
        folders: Callable[[Any], Iterable[Path]],
        keep_seconds: Callable[[Any], Awaitable[float | None]] | None = None,
    ) -> None:
        """A row of its own for the module's folders in Settings → Storage.

        ``folders(state)`` are their paths. With ``keep_seconds(state)`` the
        clean-up removes files older than the seconds it answers (``None``:
        nothing now); without it they are only counted. The Mini App part
        names the area (``storageAreas``).
        """
        if any(area.name == name for area in self.storage_areas):
            raise ExtensionError(f"storage area {name!r} is added twice")
        self.storage_areas.append(StorageContribution(name, folders, keep_seconds))

    def storage_areas_for(self, state: Any) -> list[StorageArea]:
        """The areas of all modules, bound to the application's state."""
        return [
            StorageArea(
                area.name,
                list(area.folders(state)),
                partial(area.keep_seconds, state) if area.keep_seconds else None,
            )
            for area in self.storage_areas
        ]

    def _claim(self, slot: str) -> None:
        owner = self._owners.get(slot)
        if owner is not None:
            raise ExtensionError(
                f"extension {self._current!r}: the {slot} is already set by {owner!r}"
            )
        self._owners[slot] = self._current
