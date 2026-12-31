"""Texts and buttons of `/clearcache`."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.texts import Html, plain, t

CACHES = ("lyrics", "translations")
CALLBACK_PREFIX = "clearcache:"


def msg_choose() -> str:
    """What each cache holds and what emptying it means."""
    return Html(
        "\n\n".join(
            (
                f"<b>{t('clearcache-title')}</b>",
                t("clearcache-lyrics-hint"),
                t("clearcache-translations-hint"),
            )
        )
    )


def keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for name in CACHES:
        builder.button(
            text=plain(f"clearcache-{name}-button"),
            callback_data=f"{CALLBACK_PREFIX}{name}",
        )
    return builder.adjust(1).as_markup()


def msg_cleared(removed: int) -> str:
    return t("clearcache-done", count=removed)
