"""The messages between the core and a container, both directions.

These models are the contract: ``python -m app.contracts`` writes them to
``contracts/remote-extension.json``, and both sides are tested against that
file. Unknown fields are ignored on both sides, so a field can be added
without a new :data:`PROTOCOL`.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    StringConstraints,
    model_validator,
)
from pydantic.json_schema import models_json_schema

PROTOCOL = 1
TOKEN_HEADER = "X-Extension-Token"

# Icons both clients can draw; another name shows the default one.
ICONS = (
    "puzzle",
    "radar",
    "mic",
    "sparkles",
    "scissors",
    "wand",
    "headphones",
    "chart",
    "refresh",
    "send",
)

BUTTON_LENGTH = 30
LABEL_LENGTH = 60
MESSAGE_LENGTH = 3500
MAX_RESULT_BYTES = 256 * 1024
MAX_TIMEOUT_SECONDS = 86_400

TRACK_IMPORTED = "track.imported"
LYRICS_WRITTEN = "lyrics.written"

TargetKind = Literal["track", "album", "request"]
Service = Literal["llm", "library", "lyrics", "files"]
EventType = Literal["track.imported", "lyrics.written"]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")]


def _with_english(texts: dict[str, str]) -> dict[str, str]:
    if not texts.get("en", "").strip():
        raise ValueError("a text needs its English version (en)")
    return texts


def _at_most(limit: int) -> AfterValidator:
    def check(texts: dict[str, str]) -> dict[str, str]:
        for locale, text in texts.items():
            if len(text) > limit:
                raise ValueError(f"{locale}: longer than {limit} characters")
        return texts

    return AfterValidator(check)


# locale → text; a language that is missing shows the English text
Text = Annotated[dict[str, str], AfterValidator(_with_english)]
Label = Annotated[Text, _at_most(LABEL_LENGTH)]
ButtonLabel = Annotated[Text, _at_most(BUTTON_LENGTH)]


def text_in(texts: dict[str, str], locale: str) -> str:
    """The text in ``locale``, in its base language, or in English."""
    for name in (locale, locale.split("-")[0], "en"):
        if texts.get(name, "").strip():
            return texts[name].strip()
    return ""


# --- the manifest: the container's answer to GET /manifest ------------------


class Option(BaseModel):
    """One choice of a ``select`` setting."""

    value: Annotated[str, StringConstraints(min_length=1, max_length=32)]
    label: ButtonLabel


class BooleanField(BaseModel):
    """A switch."""

    type: Literal["boolean"]
    key: Identifier
    label: Label
    default: bool


class SelectField(BaseModel):
    """One of a few named values."""

    type: Literal["select"]
    key: Identifier
    label: Label
    default: str
    options: list[Option] = Field(min_length=2, max_length=8)

    @model_validator(mode="after")
    def _default_is_an_option(self) -> Self:
        values = [option.value for option in self.options]
        if self.default not in values or len(set(values)) != len(values):
            raise ValueError(f"{self.key}: bad options or default")
        return self


class NumberField(BaseModel):
    """A whole number within limits, changed step by step."""

    type: Literal["number"]
    key: Identifier
    label: Label
    default: int
    min: int
    max: int
    step: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def _default_is_within(self) -> Self:
        if not self.min <= self.default <= self.max:
            raise ValueError(f"{self.key}: the default is outside min…max")
        return self


SettingField = Annotated[
    BooleanField | SelectField | NumberField, Field(discriminator="type")
]


class Action(BaseModel):
    """Something the container does when a user asks for it."""

    id: Identifier
    label: ButtonLabel
    # what it can be done to; empty = only the module's own page starts it
    targets: list[TargetKind] = Field(default_factory=list)
    icon: str = "puzzle"
    # without a report for this long the job has failed
    timeout_seconds: int = Field(default=300, ge=5, le=MAX_TIMEOUT_SECONDS)
    # tell the user in the bot although the job was started in the Mini App
    notify: bool = False
    # the target comes with the paths of its files
    files: bool = False


class Manifest(BaseModel):
    """What a container is and can do."""

    protocol: Literal[1]
    name: Identifier
    version: Annotated[str, StringConstraints(max_length=32)] = ""
    title: ButtonLabel
    needs: list[Service] = Field(default_factory=list)
    settings: list[SettingField] = Field(default_factory=list, max_length=10)
    actions: list[Action] = Field(default_factory=list, max_length=10)
    events: list[EventType] = Field(default_factory=list)

    @model_validator(mode="after")
    def _names_are_unique(self) -> Self:
        for names in (
            [field.key for field in self.settings],
            [action.id for action in self.actions],
        ):
            if len(set(names)) != len(names):
                raise ValueError("a setting or an action is listed twice")
        return self

    def action(self, action_id: str) -> Action | None:
        """The action ``action_id``, if there is one."""
        return next((item for item in self.actions if item.id == action_id), None)


# --- the core → the container -----------------------------------------------


class TargetTrack(BaseModel):
    """A track of a target or an event."""

    title: str | None = None
    artist: str | None = None
    disc_number: int | None = None
    track_number: int | None = None
    isrc: str | None = None
    # below the music folder; only for an action with ``files``, and in events
    path: str | None = None
    # in ``lyrics.written``
    language: str | None = None
    lyrics: str | None = None


class Target(BaseModel):
    """What the action is done to."""

    kind: TargetKind
    id: str
    artist: str | None = None
    title: str | None = None
    album: str | None = None
    year: int | None = None
    # of a track
    isrc: str | None = None
    tracks: list[TargetTrack] = Field(default_factory=list)


class ActionCall(BaseModel):
    """Body of ``POST /actions/{action}``."""

    job_id: str
    # the language to write texts in
    locale: str
    settings: dict[str, bool | int | str]
    target: Target | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class Event(BaseModel):
    """Body of ``POST /events``; may come twice, or never."""

    id: str
    type: EventType
    created_at: str
    data: EventData


class EventData(BaseModel):
    """The request an event is about, and its tracks."""

    request_id: str
    artist: str | None = None
    album: str | None = None
    tracks: list[TargetTrack] = Field(default_factory=list)


# --- the container → the core -----------------------------------------------

_PATH = re.compile(r"/[A-Za-z0-9][A-Za-z0-9/_\-.~%?&=]*")


def _is_app_path(path: str) -> str:
    if not _PATH.fullmatch(path) or ".." in path or "//" in path:
        raise ValueError("not a path of the Mini App")
    return path


class OpenPage(BaseModel):
    """A page of the module in the Mini App."""

    path: Annotated[
        str, StringConstraints(max_length=300), AfterValidator(_is_app_path)
    ]


class Result(BaseModel):
    """What an action has done."""

    # plain text in the locale of the call
    message: Annotated[str, StringConstraints(max_length=MESSAGE_LENGTH)] | None = None
    # for the module's own page
    data: dict[str, Any] | None = None
    open: OpenPage | None = None


class ActionAnswer(BaseModel):
    """Body of a ``200`` to an action: it is done already."""

    result: Result


class Refusal(BaseModel):
    """Body of a ``4xx`` to an action, or of a failed job, for the user."""

    message: Annotated[str, StringConstraints(max_length=MESSAGE_LENGTH)] = ""


class JobReport(BaseModel):
    """Body of ``POST /api/v1/extension/jobs/{job_id}``: progress or the end."""

    progress: int | None = Field(default=None, ge=0, le=100)
    note: Annotated[str, StringConstraints(max_length=200)] | None = None
    result: Result | None = None
    error: Refusal | None = None

    @model_validator(mode="after")
    def _one_end(self) -> Self:
        if self.result is not None and self.error is not None:
            raise ValueError("a job either has a result or an error")
        if self.result is not None:
            size = len(self.result.model_dump_json().encode())
            if size > MAX_RESULT_BYTES:
                raise ValueError(f"a result over {MAX_RESULT_BYTES} bytes")
        return self


class PreviousResults(BaseModel):
    """Results of the same user's earlier jobs of the action, newest first."""

    results: list[Result]


class LlmRequest(BaseModel):
    """Body of ``POST /api/v1/extension/llm``."""

    system: Annotated[str, StringConstraints(min_length=1, max_length=65_536)]
    user: Annotated[str, StringConstraints(min_length=1, max_length=65_536)]
    temperature: float = Field(default=0.3, ge=0, le=2)
    max_tokens: int = Field(default=2000, ge=1, le=4000)


class LlmAnswer(BaseModel):
    """What the model wrote."""

    text: str


class PlayedTrack(BaseModel):
    """A track of the library that was played lately."""

    artist: str
    title: str
    album: str | None = None
    plays: int
    # ISO time of the last play
    played: str


class PlayedTracks(BaseModel):
    """Answer of ``GET /api/v1/extension/library/played``, most played first."""

    tracks: list[PlayedTrack]


class LibraryAlbum(BaseModel):
    """Answer of ``GET /api/v1/extension/library/albums/{id}``."""

    artist: str | None = None
    name: str | None = None
    year: int | None = None
    genre: str | None = None
    tracks: list[TargetTrack]


class TrackName(BaseModel):
    """A track by its names."""

    artist: Annotated[str, StringConstraints(max_length=300)]
    title: Annotated[str, StringConstraints(max_length=300)]


class LookupRequest(BaseModel):
    """Body of ``POST /api/v1/extension/library/lookup``."""

    tracks: list[TrackName] = Field(max_length=50)


class LookupAnswer(BaseModel):
    """For every track the album of the library that has it, or ``null``."""

    found: list[str | None]


Event.model_rebuild()


# (who calls, method, path, body, answers by status)
class SungLyricsLine(BaseModel):
    """A line of the original; without a time in plain lyrics."""

    time_ms: int | None = None
    text: str


class SungLyrics(BaseModel):
    """What is sung in a track (``needs: lyrics``)."""

    # ISO 639-1, when it is known
    language: str | None = None
    lines: list[SungLyricsLine]


class WordTime(BaseModel):
    """A piece of a line that is lit up at once, with the space after it."""

    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    text: str = Field(max_length=500)


class WordTimesLine(BaseModel):
    """The words of a line; their texts together are the line."""

    # the line's own time; in plain lyrics the one of its first word
    time_ms: int = Field(ge=0)
    words: list[WordTime] = Field(max_length=500)


class WordTimes(BaseModel):
    """When every word of a track is sung (``needs: lyrics``)."""

    # a target's path
    path: str
    # of the file the words were timed with
    duration_ms: int = Field(gt=0)
    lines: list[WordTimesLine] = Field(min_length=1, max_length=2000)


CALLS: tuple[tuple[str, str, str, type | None, dict[int, type | None]], ...] = (
    ("core", "GET", "/manifest", None, {200: Manifest}),
    (
        "core",
        "POST",
        "/actions/{action}",
        ActionCall,
        {200: ActionAnswer, 202: None, 400: Refusal, 409: Refusal},
    ),
    ("core", "POST", "/events", Event, {200: None, 202: None, 204: None}),
    (
        "container",
        "POST",
        "/api/v1/extension/jobs/{job_id}",
        JobReport,
        {204: None, 404: None, 409: None},
    ),
    (
        "container",
        "GET",
        "/api/v1/extension/jobs/{job_id}/previous",
        None,
        {200: PreviousResults, 404: None},
    ),
    (
        "container",
        "POST",
        "/api/v1/extension/llm",
        LlmRequest,
        {200: LlmAnswer, 403: None, 429: None, 502: None, 503: None},
    ),
    (
        "container",
        "GET",
        "/api/v1/extension/library/played",
        None,
        {200: PlayedTracks, 403: None, 502: None},
    ),
    (
        "container",
        "GET",
        "/api/v1/extension/library/albums/{album_id}",
        None,
        {200: LibraryAlbum, 403: None, 404: None, 502: None},
    ),
    (
        "container",
        "POST",
        "/api/v1/extension/library/lookup",
        LookupRequest,
        {200: LookupAnswer, 403: None, 502: None},
    ),
    (
        "container",
        "GET",
        "/api/v1/extension/lyrics",
        None,
        {200: SungLyrics, 403: None, 404: None},
    ),
    (
        "container",
        "PUT",
        "/api/v1/extension/lyrics/words",
        WordTimes,
        {204: None, 403: None, 404: None, 409: None},
    ),
    # the bodies of the next two are files
    (
        "container",
        "GET",
        "/api/v1/extension/files",
        None,
        {200: None, 403: None, 404: None},
    ),
    (
        "container",
        "PUT",
        "/api/v1/extension/files/instrumental",
        None,
        {204: None, 403: None, 404: None, 422: None, 500: None},
    ),
)


def contract_document() -> dict[str, Any]:
    """The protocol as one JSON document: calls, limits and schemas."""
    models = {
        model
        for _, _, _, body, answers in CALLS
        for model in (body, *answers.values())
        if model is not None
    }
    _, definitions = models_json_schema(
        [(model, "validation") for model in sorted(models, key=lambda m: m.__name__)],
        ref_template="#/schemas/{model}",
    )
    return {
        "title": "Ownify remote extension protocol",
        "protocol": PROTOCOL,
        "header": TOKEN_HEADER,
        "icons": list(ICONS),
        "limits": {
            "button_length": BUTTON_LENGTH,
            "label_length": LABEL_LENGTH,
            "result_bytes": MAX_RESULT_BYTES,
        },
        "calls": [
            {
                "from": caller,
                "method": method,
                "path": path,
                "body": body.__name__ if body else None,
                "answers": {
                    str(status): model.__name__ if model else None
                    for status, model in answers.items()
                },
            }
            for caller, method, path, body, answers in CALLS
        ],
        "schemas": definitions["$defs"],
    }
