"""The buttons of a request's card."""

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup

from app.core.access import AccessList
from app.core.backend_client import BackendClient
from app.core.remote_extensions import RemoteContainers, card_rows, with_rows
from app.core.sharing import REQUEST_PAYLOAD, share_button
from app.internal_api.envelope import NotifyEnvelope
from app.internal_api.keyboards import build_artist_button, build_translate_keyboard
from app.internal_api.kinds import NotificationKind
from app.internal_api.messages import share_text


def reply_markup_for(
    envelope: NotifyEnvelope, kind: NotificationKind
) -> InlineKeyboardMarkup | None:
    """Pick the reply markup for a card edit.

    The kind's buttons (an extension's `[ ❌ Cancel ]`, a question's yes / no
    pair), then on a final summary Translate and About the artist; every
    other edit passes ``None``, which removes the buttons (terminal states
    must not stay cancellable).
    """
    if kind.keyboard is None:
        return _summary_markup(envelope, kind)
    own = kind.keyboard(envelope.request_id, envelope.payload)
    if not kind.translatable:
        return own
    summary = _summary_markup(envelope, kind)
    return with_rows(own, summary.inline_keyboard if summary is not None else [])


def _summary_markup(
    envelope: NotifyEnvelope, kind: NotificationKind
) -> InlineKeyboardMarkup | None:
    """The buttons of a final summary: Translate, then About the artist."""
    markup = translate_markup(envelope, kind)
    if envelope.payload.get("artist_known") is not True:
        return markup
    rows = list(markup.inline_keyboard) if markup is not None else []
    rows.append([build_artist_button(envelope.request_id)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def final_markup(
    bot: Bot,
    backend_client: BackendClient,
    envelope: NotifyEnvelope,
    kind: NotificationKind,
    remotes: RemoteContainers | None,
    access: AccessList | None,
) -> InlineKeyboardMarkup | None:
    """The buttons of a card; a final summary can be shared, and has what the
    modules offer."""
    markup = reply_markup_for(envelope, kind)
    if kind.shareable:
        payload = f"{REQUEST_PAYLOAD}{envelope.request_id}"
        button = await share_button(bot, access, payload, share_text(envelope.payload))
        markup = with_rows(markup, [[button]] if button is not None else [])
    if remotes is None or not (kind.terminal and kind.translatable):
        return markup
    containers = await remotes.get(backend_client, envelope.telegram_user_id)
    one_track = bool(envelope.payload.get("track_title"))
    return with_rows(markup, card_rows(containers, one_track, envelope.request_id))


def translate_markup(
    envelope: NotifyEnvelope, kind: NotificationKind
) -> InlineKeyboardMarkup | None:
    """`[ 🌐 Translate (N tracks) ]` on a final summary with untranslated
    lyrics, unless translation is switched off on the server."""
    if not kind.translatable:
        return None
    tracks = envelope.payload.get("untranslated_tracks")
    if not isinstance(tracks, int) or tracks <= 0:
        return None
    if envelope.payload.get("translation_available") is False:
        return None
    return build_translate_keyboard(envelope.request_id, tracks)
