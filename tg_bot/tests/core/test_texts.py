"""The bot's texts: languages, fallback, escaping, modules' catalogs."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from pathlib import Path

import pytest

from app.core import texts
from app.core.messages import msg_help, msg_start
from app.core.texts import CatalogError, Catalogs, Html, plain, t, use_locale

LANGUAGES = """[
  {"locale": "en", "name": "English", "direction": "ltr", "reviewed": true},
  {"locale": "ru", "name": "Русский", "direction": "ltr", "reviewed": true},
  {"locale": "ar", "name": "العربية", "direction": "rtl", "reviewed": false}
]"""
EN = """
commands = Commands
hello = Hello, <b>{ $name }</b>
only-english = Only here
files = { $count ->
    [one] { $count } file
   *[other] { $count } files
 }
saved = Saved { $name }, id <code>{ $id }</code>, { $count }
kind = { $value ->
    [a_b] first
   *[other] second
 }
"""
RU = """
files = { $count ->
    [one] { $count } файл
    [few] { $count } файла
   *[many] { $count } файлов
 }
hello = Привет, { $nobody }
"""
AR = """
commands =
    أوامر
    <b>/scan</b> — فحص
    /scan
saved = حفظ { $name } <code>{ $id }</code> { $count }
kind = { $value ->
    [a_b] أول
   *[other] ثان
 }
"""


@pytest.fixture
def catalogs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Catalogs:
    (tmp_path / "languages.json").write_text(LANGUAGES, encoding="utf-8")
    for locale, source in (("en", EN), ("ru", RU), ("ar", AR)):
        (tmp_path / locale).mkdir()
        (tmp_path / locale / "bot.ftl").write_text(source, encoding="utf-8")
    loaded = Catalogs(tmp_path)
    monkeypatch.setattr(texts, "_catalogs", loaded)
    return loaded


def _module(folder: Path, source: str) -> Path:
    (folder / "locales" / "en").mkdir(parents=True)
    (folder / "locales" / "en" / "bot.ftl").write_text(source, encoding="utf-8")
    return folder / "locales"


def test_start_and_help_follow_the_locale(locale: Callable[[str], None]) -> None:
    assert msg_start().startswith("🎵 <b>Welcome to Ownify!</b>\n\nOwnify looks after")
    assert "\n/scan — add new folders of the library\n" in msg_help()

    locale("ru")

    assert msg_start().startswith("🎵 <b>Добро пожаловать в Ownify!</b>")
    assert "/scan — добавить новые папки библиотеки" in msg_help()


@pytest.mark.usefixtures("catalogs")
class TestRendering:
    def test_plurals_and_grouping(self) -> None:
        with use_locale("ru"):
            assert t("files", count=1) == "1 файл"
            assert t("files", count=3) == "3 файла"
            assert t("files", count=11) == "11 файлов"
            assert t("files", count=12345) == "12\u00a0345 файлов"
        assert t("files", count=12345) == "12,345 files"

    def test_arguments_are_escaped_and_html_is_not(self) -> None:
        assert t("hello", name="<i> & co") == "Hello, <b>&lt;i&gt; &amp; co</b>"
        assert t("hello", name=Html("<i>x</i>")) == "Hello, <b><i>x</i></b>"
        assert t("hello", name=None) == "Hello, <b></b>"

    def test_plain_has_no_markup(self) -> None:
        assert plain("hello", name="<i> & co") == "Hello, <i> & co"

    def test_a_left_to_right_text_has_no_invisible_marks(self) -> None:
        text = t("saved", name="Кино", id="abc", count=2)
        assert text == "Saved Кино, id <code>abc</code>, 2"

    def test_a_right_to_left_text_isolates_values(self) -> None:
        with use_locale("ar"):
            text = t("saved", name="OK (Live)", id="abc", count=2)
            assert text == "حفظ \u2068OK (Live)\u2069 <code>abc</code> 2"
            assert t("kind", value="a_b") == "أول"

    def test_a_command_does_not_turn_an_arabic_line_around(self) -> None:
        with use_locale("ar"):
            assert t("commands") == "أوامر\n\u200f<b>/scan</b> — فحص\n/scan"
            assert plain("commands") == "أوامر\n/scan — فحص\n/scan"

    async def test_a_task_keeps_the_locale_it_started_in(self) -> None:
        async def render() -> str:
            await asyncio.sleep(0)
            return t("files", count=1)

        with use_locale("ru"):
            task = asyncio.create_task(render())
        assert await task == "1 файл"


def test_missing_texts_are_english_and_logged_once(
    catalogs: Catalogs, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger=texts.__name__)
    with use_locale("ru"):
        assert t("only-english") == t("only-english") == "Only here"
        assert t("hello", name="Ann") == "Hello, <b>Ann</b>"
        assert t("no-such-id") == "no-such-id"
    with use_locale("xx"):
        assert t("only-english") == "Only here"

    lines = [record.getMessage().split(":")[0] for record in caplog.records]
    assert lines == [
        "missing text only-english [ru]",
        "missing text hello [ru]",
        "missing text no-such-id [ru]",
        "missing text no-such-id [en]",
        "missing text only-english [xx]",
    ]


def test_modules_add_texts(catalogs: Catalogs, tmp_path: Path) -> None:
    folder = _module(tmp_path / "hello", "hello-text = From a module: { hello }\n")

    catalogs.use_modules({"hello": folder})

    assert t("hello-text", name="Ann") == "From a module: Hello, <b>Ann</b>"
    with use_locale("ru"):
        assert t("hello-text", name="Ann") == "From a module: Hello, <b>Ann</b>"


@pytest.mark.parametrize("message_id", ["hello", "files", "other-text"])
def test_a_module_cannot_take_foreign_ids(
    catalogs: Catalogs, tmp_path: Path, message_id: str
) -> None:
    folder = _module(tmp_path / "hello", f"{message_id} = Mine\n")

    with pytest.raises(CatalogError, match=message_id):
        catalogs.use_modules({"hello": folder})
    assert t("only-english") == "Only here"


def test_catalogs_that_are_not_there(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match="no text catalogs"):
        Catalogs(tmp_path / "nowhere")
