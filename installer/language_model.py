"""The language model that translates the lyrics."""

from __future__ import annotations

from typing import NamedTuple

from installer.setup import Setup
from installer.terminal import Choice
from installer.texts import t
from installer.web import UnreachableError

OPENAI, DEEPSEEK, OLLAMA, OTHER, NONE = "openai", "deepseek", "ollama", "other", "none"


class _Provider(NamedTuple):
    address: str
    model: str
    # the same place as seen from this computer
    seen_here: str = ""


_PROVIDERS = {
    OPENAI: _Provider("https://api.openai.com/v1", "gpt-4o-mini"),
    DEEPSEEK: _Provider("https://api.deepseek.com/v1", "deepseek-chat"),
    OLLAMA: _Provider(
        "http://host.docker.internal:11434/v1",
        "qwen2.5:14b",
        "http://127.0.0.1:11434/v1",
    ),
}


def _now(setup: Setup) -> str:
    backend = setup.project.backend
    if not backend.get("LLM_API_KEY"):
        return OPENAI if setup.project.is_new else NONE
    address = backend.get("LLM_BASE_URL").rstrip("/")
    known = (key for key, one in _PROVIDERS.items() if one.address == address)
    return next(known, OTHER)


def _check_address(address: str) -> str | None:
    if address.startswith(("http://", "https://")):
        return None
    return t("The address begins with http:// or https://")


def ask(setup: Setup) -> None:
    """Provider, key and model."""
    terminal, backend = setup.terminal, setup.project.backend
    terminal.heading(t("Translation of lyrics"))
    terminal.say(
        t("A language model translates them. Without one they stay in the original.")
    )
    now = _now(setup)
    way = terminal.choose(
        t("Which model?"),
        [
            Choice(OPENAI, "OpenAI"),
            Choice(DEEPSEEK, "DeepSeek"),
            Choice(OLLAMA, t("Ollama on this computer")),
            Choice(OTHER, t("another one with an OpenAI-compatible address")),
            Choice(NONE, t("none for now")),
        ],
        now,
    )
    if way == NONE:
        if now != NONE:
            backend.set("LLM_API_KEY", "")
        return
    provider = _PROVIDERS.get(way, _Provider(backend.get("LLM_BASE_URL"), ""))
    if way == OTHER:
        address = terminal.ask(
            t("Address"), provider.address, check=_check_address, required=True
        )
        provider = _Provider(address.rstrip("/"), "")
    kept = way == now
    key = _ask_key(setup, way, backend.get("LLM_API_KEY") if kept else "")
    model = terminal.ask(
        t("Name of the model"),
        (backend.get("LLM_MODEL") if kept else "") or provider.model,
        required=True,
    )
    backend.set("LLM_BASE_URL", provider.address)
    backend.set("LLM_API_KEY", key)
    backend.set("LLM_MODEL", model)
    _try(setup, provider.seen_here or provider.address, key, model)


def _ask_key(setup: Setup, way: str, current: str) -> str:
    if way == OLLAMA:
        # it asks for none, but an empty one means "no model"
        return current or "ollama"
    return setup.terminal.ask_secret(t("API key"), current, required=True)


def _try(setup: Setup, address: str, key: str, model: str) -> None:
    """Say whether the key and the model are right; it costs nothing."""
    terminal = setup.terminal
    web = setup.web(address, {"Authorization": f"Bearer {key}"})
    try:
        answer = web.get("/models")
    except UnreachableError as error:
        terminal.warn(t("It does not answer: {error}", error=error))
        return
    if answer.status in (401, 403):
        terminal.warn(t("It refuses this key. Lyrics will stay in the original."))
        return
    data = answer.json()
    listed = data.get("data") if isinstance(data, dict) else None
    names = [str(one.get("id")) for one in listed or [] if isinstance(one, dict)]
    if not answer.ok or not names:
        terminal.warn(t("It does not tell its models, so nothing is tried."))
    elif model in names:
        terminal.good(t("The key and the model are right."))
    else:
        terminal.warn(t("The key is right, but it has no model {model}.", model=model))
