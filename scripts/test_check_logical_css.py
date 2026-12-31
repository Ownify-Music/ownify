"""Tests of the check of the Mini App's directions and colours."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import check_logical_css as checker

PAGE = "mini_app/src/features/home/HomePage.tsx"


def _found(text: str, path: str = PAGE) -> list[str]:
    return [p.message.split("'")[1] for p in checker.check_file(path, text)]


class CheckFileTest(unittest.TestCase):
    def test_a_physical_utility_is_a_problem(self) -> None:
        for utility in (
            "ml-2",
            "-mr-1.5",
            "pl-[3px]",
            "pr-px",
            "left-0",
            "right-auto",
            "left-1/2",
            "text-left",
            "text-right",
            "float-right",
            "border-l",
            "border-r-2",
            "rounded-l",
            "rounded-tr-lg",
        ):
            with self.subTest(utility=utility):
                self.assertEqual(
                    _found(f'<p className="flex {utility} gap-1" />'), [utility]
                )

    def test_a_variant_does_not_hide_a_utility(self) -> None:
        self.assertEqual(_found("'hover:ml-2 md:text-left'"), ["ml-2", "text-left"])

    def test_a_physical_style_is_a_problem(self) -> None:
        self.assertEqual(len(_found("style={{ marginLeft: 4, left: 0 }}")), 2)
        self.assertEqual(
            len(_found("a { padding-right: 4px; left: 0; text-align: left }", "x.css")),
            3,
        )

    def test_logical_and_symmetric_utilities_are_allowed(self) -> None:
        text = (
            '<p className="ms-2 pe-1 start-0 text-end border-s rounded-e-lg'
            ' inset-x-4 mx-auto border-line rounded-full placeholder:text-faint" />\n'
            "const right = left - 1; // ml-2 left-to-right #fff\n"
            "/* pl-8\n #000000 */\n"
            "const direction = 'right-to-left';\n"
        )

        self.assertEqual(_found(text), [])

    def test_an_own_colour_is_a_problem_outside_the_tokens(self) -> None:
        text = "color: #a1b2c3; background: rgba(0, 0, 0, 0.5);"

        self.assertEqual(_found(text), ["#a1b2c3", "rgba(0, 0, 0, 0.5)"])
        self.assertEqual(_found(text, checker.TOKENS), [])

    def test_a_link_to_a_place_and_an_entity_are_no_colours(self) -> None:
        self.assertEqual(_found('<a href="#section">&#123;</a>'), [])

    def test_a_theme_of_its_own_is_a_problem(self) -> None:
        text = "'dark:bg-ink' var(--tg-theme-bg-color)"

        self.assertEqual(_found(text), ["dark:bg-ink", "--tg-theme-bg-color"])

    def test_the_line_is_that_of_the_file(self) -> None:
        problems = checker.check_file(PAGE, "/* one\ntwo */\n'ml-2'\n")

        self.assertEqual([p.line for p in problems], [3])


class FindProblemsTest(unittest.TestCase):
    def test_reads_the_core_and_the_modules_but_not_copies_and_tests(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for path in (
                "mini_app/src/App.tsx",
                "mini_app/src/App.test.tsx",
                "mini_app/src/extensions/index.ts",
                "mini_app/src/extensions/hello/Page.tsx",
                "extensions/hello/mini_app/Page.tsx",
                "extensions/hello/backend/page.ts",
            ):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("'ml-2'", encoding="utf-8")

            problems = checker.find_problems(root)

        self.assertEqual(
            [p.path for p in problems],
            [
                "mini_app/src/App.tsx",
                "mini_app/src/extensions/index.ts",
                "extensions/hello/mini_app/Page.tsx",
            ],
        )


if __name__ == "__main__":
    unittest.main()
