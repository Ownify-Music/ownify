from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from installer.env_files import EnvFile, quoted, unquoted

_VALUES = [
    "",
    "plain",
    "socks5://me:pa_ss@host:1080",
    "with space",
    "a#b # c",
    "dollar$HOME${X}",
    "it's",
    "both \" and ' and $x",
    "back\\slash",
    "back\\slash $and 'quote'",
    "пароль!",
    "=lead",
]


class QuotingTests(unittest.TestCase):
    def test_what_is_written_is_read_again(self) -> None:
        for value in _VALUES:
            with self.subTest(value=value):
                self.assertEqual(unquoted(quoted(value)), value)

    def test_a_line_break_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            quoted("a\nb")

    def test_comments_behind_a_value_are_not_part_of_it(self) -> None:
        self.assertEqual(unquoted("abc # why"), "abc")
        self.assertEqual(unquoted(" # why"), "")
        self.assertEqual(unquoted("'a # b' # why"), "a # b")

    @unittest.skipIf(shutil.which("docker") is None, "docker is not available")
    def test_compose_reads_the_same(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder)
            env = EnvFile(place / "x.env")
            names = [f"V{number}" for number in range(len(_VALUES))]
            for name, value in zip(names, _VALUES, strict=True):
                env.set(name, value or "empty")
            env.write()
            shutil.copy(place / "x.env", place / ".env")
            lines = "".join(f"      R{name}: ${{{name}}}\n" for name in names)
            (place / "compose.yml").write_text(
                "services:\n  a:\n    image: x\n    env_file: x.env\n"
                f"    environment:\n{lines}",
                encoding="utf-8",
            )
            done = subprocess.run(
                ["docker", "compose", "config", "--format", "json"],
                cwd=place,
                capture_output=True,
                encoding="utf-8",
                check=False,
            )
            if done.returncode != 0:
                self.skipTest(done.stderr)
            read = json.loads(done.stdout)["services"]["a"]["environment"]
        for name, value in zip(names, _VALUES, strict=True):
            with self.subTest(value=value):
                # `config` writes a dollar sign twice
                wanted = (value or "empty").replace("$", "$$")
                self.assertEqual(read[name], wanted)
                self.assertEqual(read[f"R{name}"], wanted)


class EnvFileTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / ".env"

    def test_everything_else_stays(self) -> None:
        self.path.write_bytes(b"# top\r\nA=1\r\n\r\n#B=2\r\nC=3 # why\r\n")
        env = EnvFile(self.path)
        env.set("A", "one two")
        env.set("B", "new")
        env.set("C", "3")
        self.assertEqual(env.changed(), ["A", "B"])
        env.write()
        self.assertEqual(
            self.path.read_bytes(),
            b"# top\r\nA='one two'\r\n\r\n#B=2\r\nC=3 # why\r\n\r\nB=new\r\n",
        )

    def test_the_last_of_two_lines_counts(self) -> None:
        self.path.write_text("A=\nA=2\n", encoding="utf-8")
        env = EnvFile(self.path)
        self.assertEqual(env.get("A"), "2")
        env.set("A", "3")
        env.write()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "A=\nA=3\n")

    def test_a_new_file_comes_from_the_template(self) -> None:
        template = self.path.with_name("template")
        template.write_text("# say\nA=\nB=5\n", encoding="utf-8")
        env = EnvFile(self.path, template)
        self.assertTrue(env.needs_writing())
        env.set("A", "x")
        self.assertFalse(self.path.exists())
        env.write()
        self.assertEqual(self.path.read_text(encoding="utf-8"), "# say\nA=x\nB=5\n")
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_an_emptied_value_is_a_change(self) -> None:
        self.path.write_text("A=1\n", encoding="utf-8")
        env = EnvFile(self.path)
        env.set("A", "")
        self.assertEqual(env.changed(), ["A"])

    def test_nothing_changed_nothing_to_write(self) -> None:
        self.path.write_text("A='1'\n", encoding="utf-8")
        env = EnvFile(self.path)
        env.set("A", "1")
        self.assertFalse(env.needs_writing())


if __name__ == "__main__":
    unittest.main()
