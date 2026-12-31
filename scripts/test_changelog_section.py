"""Tests of the release-notes cutter."""

from __future__ import annotations

import os
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

import changelog_section as changelog

ENGLISH = """# Changelog

Intro text.

## [Unreleased]

### Added

- Something new.

## [0.2.0] - 2027-01-15

### Fixed

- A fix.

## [0.1.0] - 2026-12-05

The first release.

### Added

- Library registration.

[Unreleased]: https://example.org/compare/v0.2.0...HEAD
[0.2.0]: https://example.org/releases/tag/v0.2.0
[0.1.0]: https://example.org/releases/tag/v0.1.0
"""

RUSSIAN = """# Журнал изменений

## [0.1.0] - 2026-12-05

Первый выпуск.

[0.1.0]: https://example.org/releases/tag/v0.1.0
"""


class SectionTest(unittest.TestCase):
    def test_the_section_stops_at_the_next_heading(self) -> None:
        self.assertEqual(changelog.section(ENGLISH, "0.2.0"), "### Fixed\n\n- A fix.")

    def test_the_last_section_stops_at_the_link_definitions(self) -> None:
        text = changelog.section(ENGLISH, "0.1.0")

        self.assertTrue(text.startswith("The first release."))
        self.assertTrue(text.endswith("- Library registration."))

    def test_a_missing_version_is_an_error(self) -> None:
        with self.assertRaisesRegex(changelog.ChangelogError, "no section for 0.3.0"):
            changelog.section(ENGLISH, "0.3.0")

    def test_an_undated_heading_is_an_error(self) -> None:
        text = "## [0.3.0]\n\n- Not released yet.\n"

        with self.assertRaisesRegex(changelog.ChangelogError, "has no date"):
            changelog.section(text, "0.3.0")

    def test_an_empty_section_is_an_error(self) -> None:
        text = "## [0.3.0] - 2027-02-01\n\n## [0.2.0] - 2027-01-15\n\n- A fix.\n"

        with self.assertRaisesRegex(changelog.ChangelogError, "is empty"):
            changelog.section(text, "0.3.0")

    def test_unreleased_is_never_a_version(self) -> None:
        with self.assertRaises(changelog.ChangelogError):
            changelog.parse_version("Unreleased")


class VersionTest(unittest.TestCase):
    def test_a_tag_and_a_bare_version_give_the_same_version(self) -> None:
        self.assertEqual(changelog.parse_version("v0.1.0"), "0.1.0")
        self.assertEqual(changelog.parse_version("0.15.0"), "0.15.0")

    def test_a_partial_version_is_an_error(self) -> None:
        for text in ("v1", "0.1", "0.1.0-rc.1", "release-0.1.0"):
            with self.subTest(text=text), self.assertRaises(changelog.ChangelogError):
                changelog.parse_version(text)


class ReleaseNotesTest(unittest.TestCase):
    def test_the_russian_section_is_folded_after_the_english_one(self) -> None:
        notes = changelog.release_notes(ENGLISH, RUSSIAN, "0.1.0")

        english_end = notes.index("- Library registration.")
        details = notes.index("<details>")
        self.assertLess(english_end, details)
        self.assertIn("<summary>Русская версия</summary>\n\nПервый выпуск.", notes)
        self.assertTrue(notes.endswith("</details>\n"))

    def test_a_version_missing_from_one_file_is_an_error(self) -> None:
        with self.assertRaisesRegex(changelog.ChangelogError, "CHANGELOG.ru.md"):
            changelog.release_notes(ENGLISH, RUSSIAN, "0.2.0")


class MainTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        (root / "CHANGELOG.md").write_text(ENGLISH, encoding="utf-8")
        (root / "CHANGELOG.ru.md").write_text(RUSSIAN, encoding="utf-8")
        previous = os.getcwd()
        os.chdir(root)
        self.addCleanup(os.chdir, previous)

    def test_the_notes_are_printed_for_a_tag(self) -> None:
        output = mock.MagicMock()

        with mock.patch.object(changelog.sys, "stdout") as stdout:
            stdout.buffer = output
            code = changelog.main(["v0.1.0"])

        self.assertEqual(code, 0)
        printed = output.write.call_args.args[0].decode("utf-8")
        self.assertIn("Первый выпуск.", printed)

    def test_a_missing_section_exits_with_one(self) -> None:
        errors = StringIO()

        with redirect_stderr(errors):
            code = changelog.main(["v0.2.0"])

        self.assertEqual(code, 1)
        self.assertIn("CHANGELOG.ru.md: no section for 0.2.0", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
