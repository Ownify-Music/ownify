"""Tests of the public documentation checks (``unittest discover -s scripts``)."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

# ``unittest discover -s scripts`` puts this folder on the import path.
import check_docs

CONFIG = """
class Settings:
    a: str = Field(default="", alias="SHARED_TOKEN")
    b: int = Field(default=1, validation_alias="OWN_LIMIT")
"""


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _project(**overrides: str) -> dict[str, str]:
    files = {
        "backend/app/config.py": CONFIG,
        "tg_bot/app/config.py": "",
        "backend/.env.example": "# own\nOWN_LIMIT=1\n",
        "tg_bot/.env.example": "",
        ".env.example": "SHARED_TOKEN=\n",
        "README.md": "# A\n\n## B\n\n```\nx\n```\n",
        "README.ru.md": "# А\n\n## Б\n\n```\nx\n```\n",
        "SETUP.md": "# S\n",
        "SETUP.ru.md": "# С\n",
    }
    files.update(overrides)
    return files


def _run(files: dict[str, str]) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, files)
        return [p.message for p in check_docs.run(root)]


class AnchorRuleTest(unittest.TestCase):
    def test_punctuation_and_underscores_are_dropped(self) -> None:
        self.assertEqual(
            check_docs.anchor_of("9. Lyrics Service (`lyrics_service.py`)"),
            "9-lyrics-service-lyricsservicepy",
        )

    def test_runs_of_hyphens_collapse(self) -> None:
        self.assertEqual(
            check_docs.anchor_of("8. Secrets & Configuration"),
            "8-secrets-configuration",
        )
        self.assertEqual(
            check_docs.anchor_of("4.1 CI / Pre-Merge Check"), "41-ci-pre-merge-check"
        )

    def test_cyrillic_letters_stay(self) -> None:
        self.assertEqual(check_docs.anchor_of("Шаг 1: Бот"), "шаг-1-бот")


class EnvParserTest(unittest.TestCase):
    def test_assignments_and_commented_assignments(self) -> None:
        text = "# header\nA_B=1\n# C_D=\n  E_F = x\nnot_upper=1\n# prose: G_H\n"
        self.assertEqual(check_docs.env_example_names(text), {"A_B", "C_D", "E_F"})

    def test_aliases_of_both_pydantic_styles(self) -> None:
        self.assertEqual(
            check_docs.settings_read(CONFIG), {"SHARED_TOKEN", "OWN_LIMIT"}
        )


class LinksTest(unittest.TestCase):
    def test_a_clean_project_has_no_problems(self) -> None:
        self.assertEqual(_run(_project()), [])

    def test_missing_file_and_heading(self) -> None:
        problems = _run(
            _project(
                **{
                    "README.md": "# A\n\n## B\n\n[x](b.md) [y](SETUP.md#s) "
                    "[z](SETUP.md#nope)\n\n```\nx\n```\n"
                }
            )
        )
        self.assertEqual(
            problems,
            [
                "link to a missing file: b.md",
                "link to a missing heading: SETUP.md#nope",
            ],
        )

    def test_only_public_documents_are_checked(self) -> None:
        problems = _run(_project(**{"notes/a.md": "[x](b.md)", "NOTES.md": "[x](b)"}))
        self.assertEqual(problems, [])

    def test_links_inside_code_are_ignored(self) -> None:
        problems = _run(
            _project(
                **{
                    "SETUP.md": "# S\n\n```\n[x](b.md)\n```\n",
                    "SETUP.ru.md": "# С\n\n```\nx\n```\n",
                }
            )
        )
        self.assertEqual(problems, [])


class TrackedFilesTest(unittest.TestCase):
    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)

    def test_untracked_documents_and_link_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(
                root,
                _project(
                    **{
                        "README.md": "# A\n\n## B\n\n[e](.env)\n\n```\nx\n```\n",
                        ".env": "SECRET=1\n",
                        # an untracked document is not checked at all
                        "EXTENSIONS.md": "[x](missing.md)\n",
                    }
                ),
            )
            self._git(root, "init", "-q")
            self._git(
                root,
                "add",
                "README.md",
                "README.ru.md",
                "SETUP.md",
                "SETUP.ru.md",
                ".env.example",
                "backend",
                "tg_bot",
            )
            problems = [p.message for p in check_docs.run(root)]
        self.assertEqual(problems, ["link to a file git does not track: .env"])


class SettingsTest(unittest.TestCase):
    def test_a_setting_missing_from_the_examples(self) -> None:
        config = CONFIG + '    c: str = Field(default="", alias="NEW_KNOB")\n'
        problems = _run(_project(**{"backend/app/config.py": config}))
        self.assertEqual(
            problems, ["NEW_KNOB (read in backend/app/config.py) is not listed"]
        )

    def test_module_settings_and_services_are_found_by_their_layout(self) -> None:
        problems = _run(
            _project(
                **{
                    "extensions/demo/backend/settings.py": 'x = Field(alias="MOD_KNOB")\n',
                    "extensions/demo/.env.example": "",
                    "extensions/demo/tg_bot/settings.py": 'z = Field(alias="BOT_KNOB")',
                    "extensions/demo/services/box/app/config.py": 'y = Field(alias="BOX_KNOB")',
                    "extensions/demo/services/box/.env.example": "",
                }
            )
        )
        self.assertEqual(
            problems,
            [
                "MOD_KNOB (read in extensions/demo/backend/settings.py) is not listed",
                "BOT_KNOB (read in extensions/demo/tg_bot/settings.py) is not listed",
                "BOX_KNOB (read in extensions/demo/services/box/app/config.py) "
                "is not listed",
            ],
        )

    def test_a_module_root_env_line_counts_as_listed(self) -> None:
        problems = _run(
            _project(
                **{
                    "extensions/demo/backend/settings.py": 'x = Field(alias="MOD_TOKEN")\n',
                    "extensions/demo/compose.env.example": "MOD_TOKEN=\n",
                }
            )
        )
        self.assertEqual(problems, [])


class PairsTest(unittest.TestCase):
    def test_translations_with_a_different_structure(self) -> None:
        problems = _run(_project(**{"README.ru.md": "# А\n\n### Б\n\n## В\n"}))
        self.assertEqual(
            problems,
            [
                "heading level 3 differs from level 2 at README.md:3",
                "3 headings, README.md has 2",
                "0 code blocks, README.md has 1",
            ],
        )

    def test_a_missing_translation(self) -> None:
        problems = _run(_project(**{"CHANGELOG.md": "# Changelog\n"}))
        self.assertEqual(problems, ["CHANGELOG.ru.md is missing"])


if __name__ == "__main__":
    unittest.main()
