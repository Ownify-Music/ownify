"""Launch feature message templates."""

from app.core.texts import t


def msg_library_open() -> str:
    return t("library-open")


def msg_mini_app_not_configured() -> str:
    return t("library-not-configured")
