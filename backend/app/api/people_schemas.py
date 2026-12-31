"""Bodies and answers of the access API: people and invitations."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.server_settings.core import MAX_LIMIT


class AccessResponse(BaseModel):
    """Who may use the server, for the bot."""

    users: list[int]
    admins: list[int]


class ActingUser(BaseModel):
    """Who asks for it."""

    telegram_user_id: int


class BotReport(BaseModel):
    """Body of ``PUT /api/v1/bot``."""

    username: str = Field(pattern=r"^\w{1,64}$")


class EveryonesRequest(BaseModel):
    """A request that is under way, as everybody sees it."""

    # only of one's own request: nobody else may open it
    request_id: str | None
    own: bool
    # whose it is, when that is somebody else and their name is known
    person: str | None
    status: str
    request_type: str
    artist_name: str | None
    album_name: str | None
    track_title: str | None
    percent: float | None
    created_at: str


class EveryonesQueue(BaseModel):
    items: list[EveryonesRequest]
    total: int


class SharedView(BaseModel):
    """The release a shared link leads to."""

    artist_name: str | None
    album_name: str | None
    # the song, when a single track was shared
    track_title: str | None
    quality: str | None
    # its album in the library; null when the files are gone
    album_id: str | None
    # gone, and an extension can bring it again
    can_request: bool


class InvitationCreated(BaseModel):
    """A new invitation; its token is not shown again."""

    id: int
    token: str
    expires_at: str


class InvitationItem(BaseModel):
    """An invitation that still works."""

    id: int
    created_at: str
    expires_at: str
    # who made it, when their name is known
    created_by: str | None = None


class InvitationList(BaseModel):
    items: list[InvitationItem]


class InvitationAccept(BaseModel):
    """Body of ``POST /api/v1/invitations/accept``."""

    token: str = Field(min_length=1, max_length=64)
    telegram_user_id: int
    name: str | None = Field(default=None, max_length=256)
    username: str | None = Field(default=None, max_length=64)


class InvitationAccepted(BaseModel):
    # false: they had access before, and the invitation still works
    joined: bool


class LimitsItem(BaseModel):
    """Limits of a person; 0 = none."""

    requests_per_day: int
    active_requests: int
    llm_tokens_per_day: int


class OwnLimitsItem(BaseModel):
    """What was set for one person; ``null`` = the limit of the server."""

    requests_per_day: int | None = None
    active_requests: int | None = None
    llm_tokens_per_day: int | None = None


class LimitsPatch(BaseModel):
    """The limits to change; one that is left out stays as it is."""

    requests_per_day: int | None = Field(default=None, ge=0, le=MAX_LIMIT)
    active_requests: int | None = Field(default=None, ge=0, le=MAX_LIMIT)
    llm_tokens_per_day: int | None = Field(default=None, ge=0, le=MAX_LIMIT)


class UseItem(BaseModel):
    """Today's use, and the requests under way."""

    requests: int
    active: int
    llm_tokens: int


class PersonItem(BaseModel):
    """Somebody who has access."""

    id: int
    name: str | None = None
    username: str | None = None
    is_admin: bool
    removable: bool
    joined_at: str | None = None
    # in force; none for an administrator
    limits: LimitsItem
    own_limits: OwnLimitsItem
    use: UseItem


class PeopleList(BaseModel):
    items: list[PersonItem]
