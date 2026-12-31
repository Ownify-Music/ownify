"""`/invite` makes a link, `/start inv_…` is what the invited person sends.

`/invite` is not in the command menu: only `/help` names it, to
administrators. The backend refuses everybody else.
"""

import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, LinkPreviewOptions, Message, User

from app.core.access import INVITATION_PAYLOAD, AccessList
from app.core.answers import alerted, explained, quietly
from app.core.backend_client import BackendClient
from app.core.identity import require_user_id
from app.core.messages import (
    msg_start,
)
from app.core.sharing import bot_link
from app.core.texts import t
from app.features.invitations.messages import (
    REVOKE_PREFIX,
    invitation_keyboard,
    msg_invitation,
)

logger = logging.getLogger(__name__)

router = Router(name="invitations")


@router.message(
    CommandStart(deep_link=True, magic=F.args.startswith(INVITATION_PAYLOAD))
)
async def on_invitation(
    message: Message,
    command: CommandObject,
    backend_client: BackendClient,
    access: AccessList,
) -> None:
    """Accept the invitation: from now on the bot answers this person."""
    user = message.from_user
    if user is None:
        return
    token = (command.args or "").removeprefix(INVITATION_PAYLOAD)
    async with explained(message):
        joined = await _accept(user, token, backend_client)
        if not joined:
            await message.answer(t("invitation-known"))
            return
        access.admit(user.id)
        await message.answer(f"{t('invitation-accepted')}\n\n{msg_start()}")


async def _accept(user: User, token: str, backend_client: BackendClient) -> bool:
    return await backend_client.accept_invitation(
        token, user.id, name=user.full_name, username=user.username
    )


@router.message(Command("invite"))
async def on_invite(message: Message, backend_client: BackendClient) -> None:
    """Answer an administrator with a new link."""
    async with explained(message):
        invitation = await backend_client.create_invitation(require_user_id(message))
        bot = await message.bot.me()  # type: ignore[union-attr]
        link = bot_link(bot.username, f"{INVITATION_PAYLOAD}{invitation['token']}")
        await message.answer(
            msg_invitation(link, datetime.fromisoformat(invitation["expires_at"])),
            reply_markup=invitation_keyboard(link, invitation["id"]),
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )


@router.callback_query(F.data.startswith(REVOKE_PREFIX))
async def on_revoke(callback: CallbackQuery, backend_client: BackendClient) -> None:
    """Make the link of the message worthless."""
    invitation_id = (callback.data or "").removeprefix(REVOKE_PREFIX)
    async with alerted(callback):
        await backend_client.revoke_invitation(invitation_id, callback.from_user.id)
        if isinstance(callback.message, Message):
            await quietly(callback.message.edit_text, text=t("invitation-revoked"))
        await callback.answer()
