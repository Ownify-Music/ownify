from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import check_upgrade_notes as check

_NOTES = {
    "CHANGELOG.md": "### Upgrading\n\n- Nothing to do.\n",
    "CHANGELOG.ru.md": "### Обновление\n\n- Делать ничего не нужно.\n",
}


class UpgradeNotesTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old, self.new = Path(folder.name, "old"), Path(folder.name, "new")
        for tree in (self.old, self.new):
            self._write(tree, ".env.example", "# why\nA=1\n")
            self._write(tree, "extensions/x/compose.yml", "services: {}\n")
            self._write(tree, "backend/alembic/versions/core_0001.py", "x = 1\n")
        self._changelogs(dict.fromkeys(_NOTES, ""))

    def _write(self, tree: Path, name: str, text: str) -> None:
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def _changelogs(self, notes: dict[str, str]) -> None:
        for name, text in notes.items():
            head = "## [1.2.0] - 2026-01-01\n\n### Added\n\n- X.\n\n"
            old = "\n## [1.1.0] - 2025-01-01\n\n### Upgrading\n\n- Old.\n"
            old = old.replace("Upgrading", "Обновление") if ".ru" in name else old
            self._write(self.new, name, head + text + old)

    def _problems(self) -> list[str]:
        return check.problems(self.old, self.new, "1.2.0")

    def test_comments_do_not_count(self) -> None:
        self._write(self.new, ".env.example", "# because\n\nA=1\n")
        self.assertEqual(self._problems(), [])

    def test_every_kind_of_change_needs_notes(self) -> None:
        for name, text in (
            (".env.example", "A=1\nB=\n"),
            ("backend/.env.example", "C=\n"),
            ("extensions/x/compose.yml", "services: {a: {}}\n"),
            ("backend/alembic/versions/core_0002.py", ""),
            ("gateway/nginx.conf", "listen 80;\n"),
        ):
            with self.subTest(name=name):
                self.setUp()
                self._write(self.new, name, text)
                found = self._problems()
                self.assertEqual(len(found), 3)
                self.assertIn(name, found[-1])
                self._changelogs(_NOTES)
                self.assertEqual(self._problems(), [])

    def test_a_heading_alone_is_not_enough(self) -> None:
        self._write(self.new, ".env.example", "A=2\n")
        english = "### Upgrading\n\n### Fixed\n\n- Y.\n"
        self._changelogs({**_NOTES, "CHANGELOG.md": english})
        found = self._problems()
        self.assertIn("CHANGELOG.md", found[0])
        self.assertEqual(len(found), 2)


if __name__ == "__main__":
    unittest.main()
