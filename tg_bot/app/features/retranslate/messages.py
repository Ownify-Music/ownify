"""Retranslate feature message templates."""

from app.core.texts import Html, t

_COMMAND = "/retranslate"
_EXAMPLES = ("", " force", " lang:en", " force lang:en")


def msg_language_picker() -> str:
    return t("choose-language")


def msg_retranslate_usage() -> str:
    return t(
        "command-usage-examples",
        usage=Html(f"<code>{_COMMAND} {{request_id}} [force] [lang:{{code}}]</code>"),
        examples=Html(
            "\n".join(
                f"<code>{_COMMAND} 9b2f6c1e...{options}</code>" for options in _EXAMPLES
            )
        ),
    )


def msg_retranslate_started(
    request_id: str, reprocessed: int, skipped: int, edited: int = 0
) -> str:
    """``edited`` of the skipped tracks have lyrics a user corrected."""
    text = t(
        "retranslate-started",
        id=request_id,
        count=reprocessed,
        skipped=skipped - edited,
    )
    return f"{text}\n✏️ {t('lyrics-edited-left', count=edited)}" if edited else text
