"""`/invite`, revoking, and `/start inv_…` of the invited person."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from aiogram.types import CallbackQuery, Message
from tests.refusals import NOT_EDITABLE, refused

from app.core.access import AccessList
from app.core.backend_client import BackendError
from app.core.handlers.start import on_help
from app.features.invitations.handlers import on_invitation, on_invite, on_revoke

TOKEN = "t" * 32
LINK = f"https://t.me/ownify_bot?start=inv_{TOKEN}"


def _message() -> Any:
    bot = MagicMock(me=AsyncMock(return_value=SimpleNamespace(username="ownify_bot")))
    user = SimpleNamespace(id=9, full_name="Eve E", username="eve")
    return SimpleNamespace(answer=AsyncMock(), bot=bot, from_user=user)


def _text(message: Any) -> str:
    return message.answer.await_args.args[0]


async def test_an_administrator_gets_a_link() -> None:
    message = _message()
    expires = "2027-01-02T10:00:00.000000+00:00"
    backend = MagicMock(
        create_invitation=AsyncMock(
            return_value={"id": 5, "token": TOKEN, "expires_at": expires}
        )
    )
    await on_invite(message, backend)
    assert LINK in _text(message)
    assert "Jan 2, 2027" in _text(message)
    [[share, revoke]] = message.answer.await_args.kwargs["reply_markup"].inline_keyboard
    assert share.url.startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2Fown")
    assert revoke.callback_data == "revoke:5"


async def test_others_are_refused() -> None:
    message = _message()
    backend = MagicMock(
        create_invitation=AsyncMock(side_effect=refused(403, "admin_only"))
    )
    await on_invite(message, backend)
    assert "Only an administrator" in _text(message)


async def test_revoking() -> None:
    message = MagicMock(spec=Message, edit_text=AsyncMock())
    callback = MagicMock(
        spec=CallbackQuery,
        data="revoke:5",
        message=message,
        from_user=SimpleNamespace(id=7),
        answer=AsyncMock(),
    )
    backend = MagicMock(revoke_invitation=AsyncMock())
    await on_revoke(callback, backend)
    backend.revoke_invitation.assert_awaited_once_with("5", 7)
    message.edit_text.assert_awaited_once()

    backend.revoke_invitation.side_effect = refused(404, "invitation_invalid")
    await on_revoke(callback, backend)
    assert callback.answer.await_args.kwargs == {"show_alert": True}

    # done, although the message is too old to say so
    backend.revoke_invitation.side_effect = None
    message.edit_text.side_effect = NOT_EDITABLE
    await on_revoke(callback, backend)
    assert callback.answer.await_args.kwargs == {}

    backend.revoke_invitation.side_effect = RuntimeError("boom")
    await on_revoke(callback, backend)
    assert callback.answer.await_args.kwargs == {"show_alert": True}


async def _open(outcome: bool | BackendError) -> tuple[str, AccessList]:
    message, access = _message(), AccessList([1])
    accept = (
        AsyncMock(side_effect=outcome)
        if isinstance(outcome, BackendError)
        else AsyncMock(return_value=outcome)
    )
    backend = MagicMock(accept_invitation=accept)
    await on_invitation(message, SimpleNamespace(args=f"inv_{TOKEN}"), backend, access)
    accept.assert_awaited_once_with(TOKEN, 9, name="Eve E", username="eve")
    return _text(message), access


async def test_the_invited_person_is_welcomed() -> None:
    text, access = await _open(True)
    assert "You have access now" in text and "Welcome to Ownify" in text
    assert await access.allows(9)


async def test_a_link_that_does_not_work() -> None:
    text, access = await _open(refused(404, "invitation_invalid"))
    assert "no longer valid" in text
    assert not await access.allows(9)


async def test_somebody_who_has_access() -> None:
    text, _ = await _open(False)
    assert "somebody else" in text


async def test_only_administrators_read_of_it_in_the_help() -> None:
    for admins, shown in (({9}, True), (set(), False)):
        message = _message()
        backend = MagicMock(
            get_access=AsyncMock(return_value=(frozenset(), frozenset(admins)))
        )
        await on_help(message, None, AccessList([9], backend))
        assert ("/invite" in _text(message)) is shown
