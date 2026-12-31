"""Schemas of the endpoints about the modules' containers (bot, Mini App)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import ExtensionJob
from app.remote.protocol import Manifest, TargetKind, text_in


class ActionTarget(BaseModel):
    """What an action is done to."""

    model_config = ConfigDict(extra="forbid")

    kind: TargetKind
    id: str = Field(min_length=1, max_length=200)


class TmaActionStart(BaseModel):
    """Body of the Mini App's start of an action."""

    model_config = ConfigDict(extra="forbid")

    target: ActionTarget | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class ActionStart(TmaActionStart):
    """Body of the bot's start of an action."""

    telegram_user_id: int


class OptionView(BaseModel):
    """One choice of a setting."""

    value: str
    label: str


class RemoteSettingView(BaseModel):
    """A setting of a container with the user's value."""

    key: str
    # boolean | select | number
    type: str
    label: str
    value: bool | int | str
    default: bool | int | str
    # select
    options: list[OptionView] = Field(default_factory=list)
    # number
    min: int | None = None
    max: int | None = None
    step: int | None = None


class RemoteActionView(BaseModel):
    """Something the container offers to do."""

    id: str
    label: str
    # track | album | request; empty = only the module's own page starts it
    targets: list[TargetKind]
    icon: str


class RemoteExtensionView(BaseModel):
    """A container that answers, in the user's language."""

    name: str
    title: str
    settings: list[RemoteSettingView]
    actions: list[RemoteActionView]


class RemoteExtensionsResponse(BaseModel):
    """The containers that answer now."""

    items: list[RemoteExtensionView]


class TmaRemoteSettingsPatch(BaseModel):
    """Body of the Mini App's change of a container's settings."""

    model_config = ConfigDict(extra="forbid")

    # null = back to the default
    values: dict[str, bool | int | str | None] = Field(max_length=10)


class RemoteSettingsPatch(TmaRemoteSettingsPatch):
    """Body of the bot's change of a container's settings."""

    telegram_user_id: int


def extension_view(
    manifest: Manifest, values: dict[str, Any], locale: str
) -> RemoteExtensionView:
    """A manifest with a user's values, its texts in one language."""
    return RemoteExtensionView(
        name=manifest.name,
        title=text_in(manifest.title, locale),
        settings=[
            RemoteSettingView(
                **field.model_dump(exclude={"label", "options"}),
                label=text_in(field.label, locale),
                value=values[field.key],
                options=[
                    OptionView(value=option.value, label=text_in(option.label, locale))
                    for option in getattr(field, "options", ())
                ],
            )
            for field in manifest.settings
        ],
        actions=[
            RemoteActionView(
                id=action.id,
                label=text_in(action.label, locale),
                targets=action.targets,
                icon=action.icon,
            )
            for action in manifest.actions
        ],
    )


class ExtensionJobResponse(BaseModel):
    """An action that runs or has ended."""

    id: str
    extension: str
    action: str
    # running | done | failed
    state: str
    progress: int | None = None
    # what the container is doing, in the user's language
    note: str | None = None
    # what it says about the end, in the user's language
    message: str | None = None
    # for the module's own page
    data: dict[str, Any] | None = None
    # a page of the module in the Mini App
    open_path: str | None = None
    error_code: str | None = None
    created_at: str


class ExtensionJobsResponse(BaseModel):
    """The latest jobs of an action, newest first."""

    items: list[ExtensionJobResponse]


def job_response(job: ExtensionJob) -> ExtensionJobResponse:
    """A job as the clients see it."""
    result = job.result or {}
    return ExtensionJobResponse(
        id=job.id,
        extension=job.extension,
        action=job.action,
        state=job.state,
        progress=job.progress,
        note=job.note,
        message=result.get("message"),
        data=result.get("data"),
        open_path=(result.get("open") or {}).get("path"),
        error_code=job.error_code,
        created_at=job.created_at,
    )
