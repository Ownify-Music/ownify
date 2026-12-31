"""Tests of the interface texts check (skipped without ``fluent.syntax``)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

try:
    import catalog_files
    import check_catalogs
except ModuleNotFoundError:
    check_catalogs = None  # type: ignore[assignment]

LANGUAGES = [
    {"locale": "en", "name": "English", "direction": "ltr", "tier": 1},
    {"locale": "ru", "name": "Русский", "direction": "ltr", "tier": 1},
]
EN = """
title-text = <b>Hi</b> { $name }
files-text =
    { $count ->
        [one] { $count } file
       *[other] { $count } files
    }
"""
RU = """
title-text = <b>Привет</b>, { $name }
files-text =
    { $count ->
        [one] { $count } файл
        [few] { $count } файла
       *[many] { $count } файлов
    }
"""
CODE = 't("title-text", name=1)\nt("files-text", count=2)\n'


@unittest.skipIf(check_catalogs is None, "fluent.syntax is not installed")
class CatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.languages(LANGUAGES)
        self.write(
            check_catalogs.BACKEND_LOCALES,
            'INTERFACE_LOCALES: tuple[str, ...] = ("en", "ru")\n',
        )
        self.write("locales/en/bot.ftl", EN)
        self.write("locales/ru/bot.ftl", RU)
        self.write("tg_bot/app/messages.py", CODE)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def languages(self, items: list[dict]) -> None:
        self.write("locales/languages.json", json.dumps(items))

    def problems(self, **options: bool) -> list[str]:
        return [str(p) for p in check_catalogs.check(self.root, **options)]

    def assertProblem(self, part: str) -> None:
        found = self.problems()
        self.assertTrue(any(part in line for line in found), f"{part!r} in {found}")

    def test_good_catalogs_have_no_problem(self) -> None:
        self.assertEqual(self.problems(strict=True), [])

    def test_the_backend_knows_the_same_languages(self) -> None:
        self.write(
            check_catalogs.BACKEND_LOCALES, 'INTERFACE_LOCALES: tuple = ("en",)\n'
        )
        self.assertProblem("INTERFACE_LOCALES ['en'], languages.json has ['en', 'ru']")
        self.write(check_catalogs.BACKEND_LOCALES, "")
        self.assertProblem("INTERFACE_LOCALES is not there")

    def test_a_missing_plural_form(self) -> None:
        self.write(
            "locales/ru/bot.ftl", RU.replace("        [few] { $count } файла\n", "")
        )
        self.assertProblem("files-text: plural without few")

    def test_a_choice_by_a_word_is_no_plural(self) -> None:
        extra = "\nkind-text = { $kind ->\n    [album] A\n   *[other] B\n }\n"
        self.write("locales/en/bot.ftl", EN + extra)
        self.write("locales/ru/bot.ftl", RU + extra)
        self.write("tg_bot/app/messages.py", CODE + 't("kind-text")')
        self.assertEqual(self.problems(), [])

    def test_placeholders_must_match(self) -> None:
        self.write("locales/ru/bot.ftl", RU.replace("$name", "$nane"))
        self.assertProblem("title-text: placeholders ['nane'], English has ['name']")

    def test_markup(self) -> None:
        self.write("locales/ru/bot.ftl", RU.replace("</b>", ""))
        self.assertProblem("title-text: <b> is not closed")
        self.write("locales/ru/bot.ftl", RU.replace("b>", "u>"))
        self.assertProblem("tags the bot may not use: u")
        self.write("locales/en/common.ftl", "shared = <b>x</b>\n")
        self.assertProblem("shared: common texts carry no markup")

    def test_a_syntax_error_names_the_line(self) -> None:
        self.write("locales/ru/bot.ftl", RU + "broken = {\n")
        self.assertProblem("locales/ru/bot.ftl:9: cannot be read")

    def test_an_id_written_twice(self) -> None:
        self.write("locales/en/common.ftl", "title-text = x\n")
        self.assertProblem("title-text: written twice")

    def test_limits_use_the_longest_form(self) -> None:
        self.write(
            "locales/en/bot.ftl",
            EN
            + "\nsave-button = { $n ->\n    [one] Save\n   *[other] "
            + "S" * 31
            + "\n }\n",
        )
        self.assertProblem("save-button: 31 characters, at most 30")

    def test_untranslated_texts_by_tier(self) -> None:
        third = {"locale": "de", "name": "Deutsch", "direction": "ltr", "tier": 2}
        self.languages([*LANGUAGES, third])
        self.write("locales/de/bot.ftl", EN.replace("files-text", "other-text"))
        found = check_catalogs.check(self.root)
        missing = [p for p in found if "not translated" in p.message]
        self.assertEqual([p.warning for p in missing], [True])
        self.assertTrue(any("English has no such text" in str(p) for p in found))
        strict = check_catalogs.check(self.root, strict=True)
        self.assertFalse(any(p.warning for p in strict))

        self.write("locales/ru/bot.ftl", RU.split("files-text")[0])
        errors = [p for p in check_catalogs.check(self.root) if not p.warning]
        self.assertTrue(any("[ru]: files-text" in str(p) for p in errors))

    def test_the_list_and_the_folders_agree(self) -> None:
        self.languages(LANGUAGES[:1])
        self.assertProblem("ru: has a folder, but is not listed")

    def test_ids_and_the_code_agree(self) -> None:
        self.write("tg_bot/app/messages.py", 't("title-text")\nt("no-such")\n')
        self.assertProblem("asks for the text no-such, which bot.ftl lacks")
        self.assertProblem("files-text: nothing uses this text")

    def test_a_prefix_in_the_code_uses_its_ids(self) -> None:
        self.write("tg_bot/app/messages.py", 't("title-text")\nt(f"files-{kind}")\n')
        self.assertEqual(self.problems(), [])

    def test_an_emoji_is_used_with_its_text(self) -> None:
        extra = "title-text-emoji = x\nlost-emoji = y\n"
        self.write("locales/en/bot.ftl", EN + extra)
        self.write("locales/ru/bot.ftl", RU + extra)
        found = self.problems()
        self.assertEqual(len(found), 1, found)
        self.assertIn("lost-emoji: nothing uses this text", found[0])

    def test_a_count_is_short(self) -> None:
        extra = "\nfiles-button = { $%s } " + "S" * 20 + "\n"
        for name, problems in (("count", 0), ("name", 1)):
            for locale, texts in (("en", EN), ("ru", RU)):
                self.write(f"locales/{locale}/bot.ftl", texts + extra % name)
            self.write("tg_bot/app/messages.py", CODE + 't("files-button")')
            self.assertEqual(len(self.problems()), problems * 2)

    def test_a_client_sees_only_its_catalogs(self) -> None:
        self.write("mini_app/src/Page.tsx", "t('title-text')")
        self.assertProblem("asks for the text title-text, which mini_app.ftl lacks")

    def test_modules(self) -> None:
        for locale in ("en", "ru"):
            self.write(
                f"extensions/hello/locales/{locale}/bot.ftl",
                "hello-text = Hi\ntitle-text = x { $name }\nother = y\n",
            )
        self.write(
            "extensions/hello/tg_bot/__init__.py",
            't("hello-text"); t("title-text"); t("other")',
        )
        self.assertProblem("title-text: is a text of the core")
        self.assertProblem("other: must start with 'hello-'")
        self.assertFalse(any("hello-text" in line for line in self.problems()))

    def test_every_problem_code_has_its_text(self) -> None:
        codes = {"codes": {"busy": ["what"], "gone": []}}
        self.write(catalog_files.PROBLEMS, json.dumps(codes))
        texts = "problem-busy = { $what } { $who }\n"
        for locale in ("en", "ru"):
            self.write(f"locales/{locale}/common.ftl", texts)
        self.assertProblem("problem-gone: this problem code has no text")
        self.assertProblem("problem-busy: the code has no params ['who']")
        for locale in ("en", "ru"):
            self.write(
                f"locales/{locale}/common.ftl",
                "problem-busy = { $what }\nproblem-gone = Gone\n",
            )
        self.assertEqual(self.problems(), [])


if __name__ == "__main__":
    unittest.main()
