"""Tests of the Mini App feature-boundary check."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import check_feature_imports as checker

SETTINGS = "mini_app/src/features/settings/SettingsPage.tsx"


class CheckFileTest(unittest.TestCase):
    def test_a_sibling_feature_import_is_a_problem(self) -> None:
        text = "import x from 'y';\nimport { A } from '../queue/hooks';\n"

        problems = checker.check_file(SETTINGS, text)

        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].line, 2)
        self.assertIn(
            "feature 'settings' imports '../queue/hooks'", problems[0].message
        )

    def test_shared_folders_and_the_own_feature_are_allowed(self) -> None:
        text = (
            "import { useSettings } from '../../hooks/useUserSettings';\n"
            "import { tmaGet } from '../../api/client';\n"
            "import { useProviders } from './hooks';\n"
            "import Card from './parts/Card';\n"
            "import React from 'react';\n"
        )

        self.assertEqual(checker.check_file(SETTINGS, text), [])

    def test_dynamic_imports_and_re_exports_count(self) -> None:
        text = (
            "export { A } from '../search/hooks';\n"
            "const page = import('../library/AlbumPage');\n"
        )

        problems = checker.check_file(SETTINGS, text)

        self.assertEqual([p.line for p in problems], [1, 2])

    def test_a_nested_file_resolves_its_own_feature(self) -> None:
        path = "mini_app/src/features/queue/parts/Row.tsx"

        self.assertEqual(checker.check_file(path, "import a from '../hooks';\n"), [])
        self.assertEqual(
            len(checker.check_file(path, "import a from '../../home/x';\n")), 1
        )

    def test_files_outside_features_are_not_checked(self) -> None:
        text = "import { useAppliedTheme } from './features/settings/hooks';\n"

        self.assertEqual(checker.check_file("mini_app/src/App.tsx", text), [])


class ExtensionBoundaryTest(unittest.TestCase):
    EXTENSION = "mini_app/src/extensions/demo/index.ts"

    def test_a_feature_reads_the_loader_but_not_an_extension(self) -> None:
        allowed = (
            "import { extensionNav } from '../../extensions';\n"
            "import type { SlotName } from '../../extensions/types';\n"
        )
        forbidden = "import Page from '../../extensions/demo/Page';\n"

        self.assertEqual(checker.check_file(SETTINGS, allowed), [])
        problems = checker.check_file(SETTINGS, forbidden)
        self.assertEqual(len(problems), 1)
        self.assertIn("from extension 'demo'", problems[0].message)

    def test_an_extension_imports_neither_features_nor_other_extensions(
        self,
    ) -> None:
        text = (
            "import { tmaGet } from '../../api/client';\n"
            "import Card from './Card';\n"
            "import type { OwnifyExtension } from '../types';\n"
            "import { useSearch } from '../../features/search/hooks';\n"
            "import Other from '../other';\n"
        )

        problems = checker.check_file(self.EXTENSION, text)

        self.assertEqual([p.line for p in problems], [4, 5])
        self.assertIn("extension 'demo'", problems[0].message)
        self.assertIn("from feature 'search'", problems[0].message)
        self.assertIn("from extension 'other'", problems[1].message)

    def test_an_extension_uses_only_what_is_made_for_it(self) -> None:
        text = (
            "import { Button } from '../../ui';\n"
            "import { useQueue } from '../../hooks/useQueue';\n"
            "import { useI18n } from '../../i18n/I18nProvider';\n"
            "import Button from '../../components/Button';\n"
            "import { extensionNav } from '..';\n"
        )

        problems = checker.check_file(self.EXTENSION, text)

        self.assertEqual([p.line for p in problems], [4, 5])
        self.assertIn("'../../components/Button'", problems[0].message)

    def test_the_loader_itself_is_not_an_extension(self) -> None:
        loader = "mini_app/src/extensions/index.ts"

        self.assertIsNone(checker.extension_of(loader))
        self.assertEqual(checker.check_file(loader, "import x from './demo';\n"), [])


class TelegramSdkTest(unittest.TestCase):
    TEXT = "import { openLink } from '@tma.js/sdk';\n"

    def test_only_the_surroundings_know_it(self) -> None:
        for path in ("mini_app/src/hooks/useBack.ts", SETTINGS):
            with self.subTest(path):
                (problem,) = checker.check_file(path, self.TEXT)
                self.assertIn("only surroundings/", problem.message)
        own = "mini_app/src/surroundings/openExternal.ts"
        self.assertEqual(checker.check_file(own, self.TEXT), [])


class CheckTreeTest(unittest.TestCase):
    def test_the_tree_is_walked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / SETTINGS
            page.parent.mkdir(parents=True)
            page.write_text("import { A } from '../queue/hooks';\n", encoding="utf-8")
            (root / "mini_app/src/features/queue").mkdir(parents=True)

            problems = checker.check(root)

        self.assertEqual([str(p) for p in problems][0].split(":")[0], SETTINGS)

    def test_a_module_part_is_checked_where_the_build_puts_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            part = root / "extensions/demo/mini_app"
            part.mkdir(parents=True)
            (part / "index.ts").write_text(
                "import { A } from '../../features/search/hooks';\n"
                "import { tmaGet } from '../../api/client';\n",
                encoding="utf-8",
            )
            copy = root / "mini_app/src/extensions/demo"
            copy.mkdir(parents=True)
            (copy / "index.ts").write_text(
                "import { A } from '../../features/search/hooks';\n", encoding="utf-8"
            )

            problems = checker.check(root)

        self.assertEqual(
            [p.path for p in problems], ["mini_app/src/extensions/demo/index.ts"]
        )
        self.assertIn("from feature 'search'", problems[0].message)


if __name__ == "__main__":
    unittest.main()
