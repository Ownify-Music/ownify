"""Texts of the bot, read from the shared Fluent catalogs.

``locales/<locale>/{common,bot}.ftl`` hold the core's messages and
``extensions/<name>/locales/<locale>/`` those of a module; English is the
source and the fallback. :func:`t` renders a message as Telegram HTML,
:func:`plain` without markup (buttons, alerts, command descriptions), both in
the locale :func:`use_locale` sets::

    with use_locale("ru"):
        t("start-text")

String arguments are escaped for HTML; an :class:`Html` argument is markup
already. Integers follow the plural rules and get digit grouping, so a year
or an id is passed as a string. A message that is missing or fails to render
is shown in English and logged once: a text never breaks a notification.
"""

from __future__ import annotations

import html
import json
import logging
import os
import re
import unicodedata
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from fluent_compiler.bundle import FluentBundle
from fluent_compiler.escapers import Escaper
from fluent_compiler.resource import FtlResource

logger = logging.getLogger(__name__)

SOURCE_LOCALE = "en"
DEFAULT_ROOT = "/app/locales"
# the catalogs the bot reads, in this order
FILES = ("common.ftl", "bot.ftl")

_MESSAGE_ID = re.compile(r"^([a-z][a-z0-9_-]*)\s*=", re.MULTILINE)
_TAG = re.compile(r"<[^>]+>")
_CODE_TAG = re.compile(r"</?code>")
# first-strong isolate … pop directional isolate
_FSI, _PDI = "\u2068", "\u2069"
_RLM = "\u200f"
# what does not decide the direction of a line: markup and isolated values
_NEUTRAL = re.compile("<[^>]+>|\u2068[^\u2069]*\u2069")


class CatalogError(RuntimeError):
    """The catalogs are missing, or a module's catalog breaks a rule."""


class Html(str):
    """Markup that is inserted as it is."""


class _Escaped(Html):
    """A value of a placeholder, already escaped."""


def _escape(value: str) -> Html:
    return _Escaped(html.escape(value))


def _isolate(parts: Sequence[str]) -> Html:
    """Join the parts of a right-to-left message.

    A value with letters gets invisible marks around it, so its own direction
    does not reorder the sentence. Values inside ``<code>`` are meant to be
    copied and stay clean.
    """
    out: list[str] = []
    in_code = False
    for part in parts:
        if isinstance(part, _Escaped):
            letters = any(char.isalpha() for char in part)
            out.append(f"{_FSI}{part}{_PDI}" if letters and not in_code else part)
            continue
        out.append(part)
        tags = _CODE_TAG.findall(part)
        if tags:
            in_code = tags[-1] == "<code>"
    return Html("".join(out))


def _right_to_left_line(line: str) -> str:
    """A line that starts with a Latin word (a command) but goes on right to left.

    Telegram lays a line out by its first letter; an invisible mark in front
    keeps such a line on the side of the others.
    """
    directions = [
        direction
        for char in _NEUTRAL.sub("", line)
        if (direction := unicodedata.bidirectional(char)) in ("L", "R", "AL")
    ]
    if directions and directions[0] == "L" and set(directions) != {"L"}:
        return _RLM + line
    return line


def _escaper(rtl: bool) -> Escaper[Html]:
    return Escaper(
        select=lambda **_kwargs: True,
        output_type=Html,
        escape=_escape,
        mark_escaped=Html,
        join=_isolate if rtl else lambda parts: Html("".join(parts)),
        name="telegram_html",
        use_isolating=False,
    )


def _argument(value: Any) -> Any:
    """What the library accepts: numbers and dates as they are, the rest as text."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, str | int | float) or hasattr(value, "isoformat"):
        return value
    return str(value)


class Catalogs:
    """The messages of the core and of the enabled modules, per locale.

    English is compiled at once, another locale when it is first used.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        try:
            languages = json.loads(
                (root / "languages.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError) as error:
            raise CatalogError(f"no text catalogs in {root}: {error}") from error
        self.directions: dict[str, str] = {
            item["locale"]: item["direction"] for item in languages
        }
        # the name of each language in itself, and which a person has checked
        self.names: dict[str, str] = {
            item["locale"]: item["name"] for item in languages
        }
        self.reviewed: frozenset[str] = frozenset(
            item["locale"] for item in languages if item["reviewed"]
        )
        self._modules: dict[str, Path] = {}
        self._bundles: dict[str, FluentBundle] = {}
        self._reported: set[tuple[str, str]] = set()
        self._ids = self._ids_of(root)
        self._bundle(SOURCE_LOCALE)

    @property
    def locales(self) -> list[str]:
        return list(self.directions)

    @property
    def modules(self) -> list[str]:
        """The modules whose catalogs are read."""
        return list(self._modules)

    def has(self, message_id: str) -> bool:
        """Whether there is such a text (English has all of them)."""
        return self._bundle(SOURCE_LOCALE).has_message(message_id)

    @staticmethod
    def _files(folder: Path, locale: str) -> list[Path]:
        paths = (folder / locale / name for name in FILES)
        return [path for path in paths if path.is_file()]

    def _ids_of(self, folder: Path) -> set[str]:
        """The ids of the English messages of ``folder``."""
        return {
            message_id
            for path in self._files(folder, SOURCE_LOCALE)
            for message_id in _MESSAGE_ID.findall(path.read_text(encoding="utf-8"))
        }

    def use_modules(self, modules: Mapping[str, Path]) -> None:
        """Read these modules' catalogs (name → its ``locales`` folder) too.

        Adds to the modules of earlier calls. Every id of a module starts
        with the module's name, so it can neither redefine a text of the core
        nor of another module.
        """
        for name, folder in modules.items():
            foreign = sorted(
                message_id
                for message_id in self._ids_of(folder)
                if not message_id.startswith(f"{name}-") or message_id in self._ids
            )
            if foreign:
                raise CatalogError(
                    f"text ids of extension {name!r} must start with "
                    f"'{name}-' and be its own: {', '.join(foreign)}"
                )
        if self._modules | modules == self._modules:
            return
        self._modules |= modules
        self._bundles.clear()
        self._bundle(SOURCE_LOCALE)

    def _bundle(self, locale: str) -> FluentBundle:
        bundle = self._bundles.get(locale)
        if bundle is None:
            folders = [self.root, *self._modules.values()]
            bundle = FluentBundle(
                locale,
                [
                    FtlResource.from_file(str(path))
                    for folder in folders
                    for path in self._files(folder, locale)
                ],
                use_isolating=False,
                escapers=[_escaper(self.directions[locale] == "rtl")],
            )
            for message_id, error in bundle.check_messages():
                logger.error(
                    "text catalog [%s], %s: %s", locale, message_id or "syntax", error
                )
            self._bundles[locale] = bundle
        return bundle

    def _report(self, message_id: str, locale: str, reason: str = "") -> None:
        if (message_id, locale) not in self._reported:
            self._reported.add((message_id, locale))
            detail = f": {reason}" if reason else ""
            logger.warning("missing text %s [%s]%s", message_id, locale, detail)

    def _render(
        self, locale: str, message_id: str, args: dict[str, Any]
    ) -> tuple[str | None, bool]:
        """``(text, rendered without a problem)``; the text is None without a message."""
        if locale not in self.directions:
            self._report(message_id, locale, "unknown language")
            return None, False
        bundle = self._bundle(locale)
        if not bundle.has_message(message_id):
            self._report(message_id, locale)
            return None, False
        try:
            text, errors = bundle.format(message_id, args)
        except Exception as error:
            self._report(message_id, locale, repr(error))
            return None, False
        if errors:
            self._report(message_id, locale, "; ".join(map(str, errors)))
        return str(text), not errors

    def format(self, locale: str, message_id: str, args: Mapping[str, Any]) -> str:
        """The message in ``locale``, else in English, else its id."""
        values = {name: _argument(value) for name, value in args.items()}
        text, clean = self._render(locale, message_id, values)
        if clean and text is not None:
            return text
        if locale != SOURCE_LOCALE:
            text, _clean = self._render(SOURCE_LOCALE, message_id, values)
        return message_id if text is None else text


_catalogs: Catalogs | None = None
_locale: ContextVar[str] = ContextVar("locale", default=SOURCE_LOCALE)


def catalogs() -> Catalogs:
    """The catalogs of this process, read from ``OWNIFY_LOCALES_DIR`` once."""
    global _catalogs
    if _catalogs is None:
        _catalogs = Catalogs(Path(os.environ.get("OWNIFY_LOCALES_DIR", DEFAULT_ROOT)))
    return _catalogs


def current_locale() -> str:
    return _locale.get()


def match_locale(tag: str | None) -> str | None:
    """The locale for a language code of Telegram, or ``None``.

    The exact locale first, then one of the same language (``pt-PT`` →
    ``pt-BR``); used when the backend, which decides, cannot be asked.
    """
    wanted = (tag or "").strip().replace("_", "-").lower()
    locales = catalogs().locales
    for locale in locales:
        if locale.lower() == wanted:
            return locale
    for locale in locales:
        if wanted and locale.split("-")[0].lower() == wanted.split("-")[0]:
            return locale
    return None


def known_locale(locale: str | None) -> str:
    """``locale`` when there is a catalog for it, else English."""
    return locale if locale in catalogs().directions else SOURCE_LOCALE


@contextmanager
def use_locale(locale: str) -> Iterator[None]:
    """Render texts in ``locale`` inside the block and in tasks started there."""
    token = _locale.set(locale)
    try:
        yield
    finally:
        _locale.reset(token)


def t(message_id: str, /, **args: Any) -> Html:
    """The message as Telegram HTML in the current locale.

    The result can be an argument of another message as it is.
    """
    locale = current_locale()
    text = catalogs().format(locale, message_id, args)
    if catalogs().directions.get(locale) == "rtl":
        text = "\n".join(map(_right_to_left_line, text.split("\n")))
    return Html(text)


def plain(message_id: str, /, **args: Any) -> str:
    """The message without markup, for places that take no HTML."""
    text = catalogs().format(current_locale(), message_id, args)
    return html.unescape(_TAG.sub("", text))
