"""Layout of the inline keyboards and the buttons several features share.

Labels differ in length between languages, and a long list is shown in pages.
"""

from collections.abc import Callable, Iterable, Sequence
from urllib.parse import quote

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.core.callbacks import encode_retry
from app.core.texts import plain

Row = Sequence[InlineKeyboardButton]

#: Characters of text that fit next to each other on a phone.
ROW_TEXT_LIMIT = 40
#: Choices on one page of a long list, two in a row.
PAGE_SIZE = 8

PREVIOUS, NEXT = "‹", "›"


def build_library_button(
    mini_app_url: str, kind: str, library_id: object
) -> InlineKeyboardButton | None:
    """`[ 📚 Open in library ]`: the Mini App page of an ``artist`` or ``album``.

    ``None`` without a Mini App or without an id.
    """
    if not library_id:
        return None
    page = f"/library/{kind}/{quote(str(library_id), safe='')}"
    return build_page_button(mini_app_url, page, plain("artist-open-button"))


def build_page_button(
    mini_app_url: str, path: str, text: str
) -> InlineKeyboardButton | None:
    """A button that opens a page of the Mini App; ``None`` without a Mini App."""
    url = mini_app_url.strip().rstrip("/")
    if not url or not path.startswith("/"):
        return None
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=f"{url}{path}"))


def rows_that_fit(rows: Iterable[Row]) -> list[list[InlineKeyboardButton]]:
    """``rows`` with those split whose labels are too long together.

    Telegram cuts the label of a button that has too little room. A row of
    one or two buttons stays as it is; a longer one is continued below once
    its labels exceed :data:`ROW_TEXT_LIMIT` characters.
    """
    return [part for row in rows for part in _split(row)]


def _split(row: Row) -> list[list[InlineKeyboardButton]]:
    if len(row) <= 2 or sum(len(b.text) for b in row) <= ROW_TEXT_LIMIT:
        return [list(row)]
    parts: list[list[InlineKeyboardButton]] = [[]]
    length = 0
    for button in row:
        if parts[-1] and length + len(button.text) > ROW_TEXT_LIMIT:
            parts.append([])
            length = 0
        parts[-1].append(button)
        length += len(button.text)
    return parts


def pager(
    page: int, pages: int, turn: Callable[[int], str]
) -> list[InlineKeyboardButton]:
    """``[ ‹ ] [ › ]`` for the pages next to ``page`` (from 1); empty for one page.

    ``turn(page)`` is the callback data that opens a page.
    """
    row = []
    if page > 1:
        row.append(InlineKeyboardButton(text=PREVIOUS, callback_data=turn(page - 1)))
    if page < pages:
        row.append(InlineKeyboardButton(text=NEXT, callback_data=turn(page + 1)))
    return row


def paged_choices(
    buttons: Sequence[InlineKeyboardButton], page: int, turn: Callable[[int], str]
) -> list[list[InlineKeyboardButton]]:
    """One page of ``buttons`` in two columns, with the pager under it.

    A page that does not exist opens the nearest one.
    """
    pages = max(1, -(-len(buttons) // PAGE_SIZE))
    page = min(max(page, 1), pages)
    shown = buttons[(page - 1) * PAGE_SIZE : page * PAGE_SIZE]
    rows = [list(shown[i : i + 2]) for i in range(0, len(shown), 2)]
    turns = pager(page, pages, turn)
    return [*rows, turns] if turns else rows


def build_retry_keyboard(request_id: str) -> InlineKeyboardMarkup:
    """`[ 🔁 Retry ]` under a failed request."""
    button = InlineKeyboardButton(
        text=plain("retry-button"), callback_data=encode_retry(request_id)
    )
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


def replace_button(
    markup: InlineKeyboardMarkup | None,
    pressed: str,
    button: InlineKeyboardButton | None,
) -> InlineKeyboardMarkup:
    """The keyboard with another button in place of the ``pressed`` one."""
    rows = [
        [
            other
            for old in row
            if (other := button if old.callback_data == pressed else old) is not None
        ]
        for row in (markup.inline_keyboard if markup is not None else [])
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row for row in rows if row])
