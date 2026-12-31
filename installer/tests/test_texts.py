"""Every text of the wizard has its Russian."""

from __future__ import annotations

import ast
import string
import unittest
from collections.abc import Iterator
from pathlib import Path

from installer import texts
from installer.modules import _FILE_MANAGER, find_modules
from installer.russian import RUSSIAN
from installer.tests.fakes import ROOT


def _said(path: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "t":
            first = node.args[0]
            if isinstance(first, ast.Constant):
                yield first.value


def _places(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


class TextTests(unittest.TestCase):
    def _compare(self, said: set[str], russian: dict[str, str]) -> None:
        self.assertEqual(said - set(russian), set(), "without Russian")
        self.assertEqual(set(russian) - said, set(), "said nowhere")
        for english, translated in russian.items():
            self.assertEqual(_places(english), _places(translated), english)

    def test_the_core(self) -> None:
        said = {text for p in (ROOT / "installer").glob("*.py") for text in _said(p)}
        said |= {_FILE_MANAGER.title, _FILE_MANAGER.about, _FILE_MANAGER.needs}
        self._compare(said, RUSSIAN)

    def test_the_modules(self) -> None:
        for name, module in find_modules(ROOT).items():
            with self.subTest(module=name):
                paths = (ROOT / "extensions" / name).glob("installer*.py")
                own = {text for path in paths for text in _said(path)} - set(RUSSIAN)
                own |= {module.about, module.needs}
                if module.title in module.russian:
                    own.add(module.title)
                self._compare(own, dict(module.russian))

    def test_the_language_is_used(self) -> None:
        self.addCleanup(texts.use, "en")
        texts.use("ru")
        self.assertEqual(texts.t("This is @{name}.", name="x_bot"), "Это @x_bot.")
        self.assertEqual(texts.t("unknown words"), "unknown words")
        texts.use("xx")
        self.assertEqual(texts.language(), "en")


if __name__ == "__main__":
    unittest.main()
