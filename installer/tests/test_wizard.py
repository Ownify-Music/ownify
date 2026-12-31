"""Whole runs: what is asked, what stands in the files, what docker hears."""

from __future__ import annotations

import os
import socket
from pathlib import Path
from unittest import mock

from installer import collection, steps, telegram
from installer.tests.fakes import WizardCase

TOKEN = "123456789:" + "a" * 35
_ME = {"ok": True, "result": {"username": "my_bot"}}
_WRITER = {"id": 42, "first_name": "Ann", "is_bot": False}
_ANSWERS = {
    "Token of the bot": TOKEN,
    "Is this you": "y",
    "reached from outside": "4",
    "Which model": "5",
    "Name [": "ann",
    "Password": "word $1",
    "Time zone": "Europe/Berlin",
}


class Clock:
    """A clock that only moves when somebody sleeps."""

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class InitTests(WizardCase):
    modules = ("karaoke", "metrics")

    def setUp(self) -> None:
        super().setUp()
        self.site.answers = {
            "getMe": _ME,
            "getUpdates": {"result": [{"message": {"from": _WRITER}}]},
            "createAdmin": {"id": "1"},
            "/ping": ".",
        }

    def test_a_first_installation(self) -> None:
        setup, person = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), 0, person.text)
        now = self.project()
        self.assertEqual(now.root.get("TELEGRAM_BOT_TOKEN"), TOKEN)
        self.assertEqual(now.root.get("TELEGRAM_ALLOWED_USER_IDS"), "42")
        self.assertEqual(now.profiles(), [])
        self.assertEqual(len(now.root.get("BACKEND_INTERNAL_TOKEN")), 64)
        self.assertEqual(now.root.get("TZ"), "Europe/Berlin")
        self.assertEqual(now.backend.get("NAVIDROME_USER"), "ann")
        self.assertEqual(now.backend.get("NAVIDROME_PASSWORD"), "word $1")
        self.assertEqual(now.backend.get("LLM_API_KEY"), "")
        self.assertEqual(now.modules(), [])
        self.assertNotIn("COMPOSE_FILE", now.root)
        self.assertEqual(
            self.docker.commands[2:],
            ["compose pull", "compose up -d --wait --remove-orphans"],
        )
        self.assertEqual(
            self.site.called("createAdmin"),
            [{"username": "ann", "password": "word $1"}],
        )
        self.assertIn("Navidrome has its administrator.", person.text)
        self.assertIn("https://t.me/my_bot", person.text)
        self.assertNotIn(TOKEN, person.text)

    def test_a_second_run_with_enter_alone_changes_nothing(self) -> None:
        for way in ("1", "2", "3", "4"):
            with self.subTest(way=way):
                answers = {
                    **_ANSWERS,
                    "reached from outside": way,
                    "Authtoken": "secret",
                    "address at ngrok": "HTTPS://My.ngrok.app/",
                    "Domain that points": "music.example.org",
                    "Address of the Mini App": "https://own.example.org/",
                    "Which model": "2",
                    "API key": "key",
                }
                for name in (".env", "backend/.env", "tg_bot/.env"):
                    (self.folder / name).unlink(missing_ok=True)
                with mock.patch.object(socket, "getaddrinfo"):
                    first, _ = self.setup_with(answers)
                    self.assertEqual(steps.init(first), 0)
                    before = self._files()
                    self.docker.commands.clear()
                    second, person = self.setup_with()
                    self.assertEqual(steps.init(second), 0)
                self.assertIn("Nothing changes.", person.text)
                self.assertEqual(self._files(), before)
                # an update is something else
                self.assertNotIn("compose pull", self.docker.commands)

    def _files(self) -> list[bytes]:
        names = (".env", "backend/.env", "tg_bot/.env")
        return [(self.folder / name).read_bytes() for name in names]

    def test_nothing_is_written_without_a_yes(self) -> None:
        setup, _ = self.setup_with({**_ANSWERS, "Write this?": "n"})
        self.assertEqual(steps.init(setup), steps.REFUSED)
        self.assertFalse((self.folder / ".env").exists())
        self.assertNotIn("compose pull", self.docker.commands)

    def test_the_ways_in(self) -> None:
        for way, profile, address in (
            ("1", "ngrok", "https://my.ngrok.app"),
            ("2", "caddy", "https://music.example.org"),
            ("3", "", "https://own.example.org"),
        ):
            with self.subTest(way=way), mock.patch.object(socket, "getaddrinfo"):
                (self.folder / ".env").unlink(missing_ok=True)
                (self.folder / "tg_bot/.env").unlink(missing_ok=True)
                setup, _ = self.setup_with(
                    {
                        **_ANSWERS,
                        "reached from outside": way,
                        "Authtoken": "secret",
                        "address at ngrok": "my.ngrok.app",
                        "Domain that points": "music.example.org",
                        "Address of the Mini App": "https://own.example.org",
                    }
                )
                self.assertEqual(steps.init(setup), 0)
                now = self.project()
                self.assertEqual(now.root.get("COMPOSE_PROFILES"), profile)
                self.assertEqual(now.bot.get("MINI_APP_URL"), address)

    def test_modules_are_switched_on(self) -> None:
        setup, person = self.setup_with(
            {**_ANSWERS, "Numbers to switch": ["1 2 3", ""]}
        )
        self.assertEqual(steps.init(setup), 0)
        now = self.project()
        self.assertEqual(now.modules(), ["karaoke", "metrics"])
        self.assertEqual(now.profiles(), ["files"])
        self.assertEqual(
            now.root.get("COMPOSE_FILE"),
            "docker-compose.yml:extensions/karaoke/compose.yml:"
            "extensions/metrics/compose.yml",
        )
        self.assertEqual(now.root.get("COMPOSE_PATH_SEPARATOR"), ":")
        self.assertTrue(now.root.get("EXTENSION_KARAOKE_TOKEN"))
        self.assertIn("Charts: http://127.0.0.1:3000", person.text)

    def test_a_token_telegram_does_not_know_is_asked_again(self) -> None:
        self.site.answers["getMe"] = [(401, {}), _ME]
        setup, person = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), 0)
        self.assertIn("Telegram does not know this token.", person.text)

    def test_somebody_else_wrote_first(self) -> None:
        others = [{"message": {"from": {"id": 7, "first_name": "Bob"}}}]
        mine = {"message": {"from": _WRITER}}
        # Telegram repeats Bob's message at once while Ann is still typing
        polls = [{"result": others}] * 20
        self.site.answers["getUpdates"] = [*polls, {"result": [*others, mine]}]
        setup, person = self.setup_with(
            {**_ANSWERS, "Is this you": ["n", "y"], "Your Telegram id": "8"}
        )
        clock = Clock()
        with mock.patch.object(telegram, "time", clock):
            self.assertEqual(steps.init(setup), 0)
        self.assertEqual(
            [question for question in person.asked if "Is this you" in question],
            ["Bob has written. Is this you? [Y/n]: "]
            + ["Ann has written. Is this you? [Y/n]: "],
        )

    def test_nobody_else_writes(self) -> None:
        others = [{"message": {"from": {"id": 7, "first_name": "Bob"}}}]
        self.site.answers["getUpdates"] = {"result": others}
        answers = {**_ANSWERS, "Is this you": "n", "Your Telegram id": "8"}
        setup, person = self.setup_with(answers)
        clock = Clock()
        with mock.patch.object(telegram, "time", clock):
            self.assertEqual(steps.init(setup), 0)
        self.assertIn("Nobody has written.", person.text)
        self.assertGreaterEqual(clock.now, 120)

    def test_where_telegram_is_blocked(self) -> None:
        del self.site.answers["getMe"]
        setup, person = self.setup_with(
            {
                **_ANSWERS,
                "Address of the proxy": "socks5://10.0.0.1:1080",
                "Your Telegram id": "7, 8",
            }
        )
        self.assertEqual(steps.init(setup), 0)
        now = self.project()
        self.assertEqual(now.bot.get("TELEGRAM_PROXY"), "socks5://10.0.0.1:1080")
        self.assertEqual(now.root.get("TELEGRAM_ALLOWED_USER_IDS"), "7,8")
        self.assertEqual(self.site.called("getUpdates"), [])

    def test_the_model_is_tried(self) -> None:
        self.site.answers["deepseek.com/v1/models"] = {
            "data": [{"id": "deepseek-chat"}]
        }
        setup, person = self.setup_with(
            {**_ANSWERS, "Which model": "2", "API key": "key"}
        )
        self.assertEqual(steps.init(setup), 0)
        self.assertIn("The key and the model are right.", person.text)
        backend = self.project().backend
        self.assertEqual(backend.get("LLM_BASE_URL"), "https://api.deepseek.com/v1")
        self.assertEqual(backend.get("LLM_MODEL"), "deepseek-chat")

    def test_images_are_built_where_they_cannot_be_fetched(self) -> None:
        self.docker.failing = ("compose pull",)
        setup, _ = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), steps.FAILED)
        self.assertIn("compose pull --ignore-buildable", self.docker.commands)

    def test_a_start_that_fails_is_told(self) -> None:
        self.docker.failing = ("compose up",)
        setup, person = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), steps.FAILED)
        self.assertIn("docker compose logs", person.text)

    def test_an_import_that_fails_does_not_end_the_wizard(self) -> None:
        music = self.folder / "elsewhere"
        music.mkdir()
        (music / "a.flac").write_bytes(b"x")
        self.docker.failing = ("--wait backend",)
        setup, person = self.setup_with(
            {
                **_ANSWERS,
                "Is there music on this computer": "y",
                "Folder with the music": str(music),
            }
        )
        self.assertEqual(steps.init(setup), 0)
        self.assertIn("Try it again with ./ownify import", person.text)
        self.assertIn("/doctor in the bot", person.text)

    def test_an_old_compose_is_refused(self) -> None:
        self.docker.outputs["compose version"] = "2.17.0"
        setup, person = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), steps.FAILED)
        self.assertIn("2.24.0", person.text)
        self.assertEqual(person.asked, [])

    def test_navidrome_with_other_users(self) -> None:
        self.site.answers |= {"createAdmin": (403, {}), "/auth/login": (401, {})}
        setup, person = self.setup_with(_ANSWERS)
        self.assertEqual(steps.init(setup), 0)
        self.assertIn("refuses this name and password", person.text)


class ModulesTests(WizardCase):
    modules = ("karaoke", "metrics")

    def setUp(self) -> None:
        super().setUp()
        (self.folder / ".env").write_text(
            "COMPOSE_FILE=docker-compose.yml:mine.yml\nENABLED_EXTENSIONS=own\n"
            "COMPOSE_PROFILES=caddy\n",
            encoding="utf-8",
        )

    def test_on_and_off_leave_the_rest(self) -> None:
        before = (self.folder / ".env").read_text(encoding="utf-8")
        setup, _ = self.setup_with()
        self.assertEqual(steps.switch_modules(setup, "on", ["karaoke", "files"]), 0)
        now = self.project()
        self.assertEqual(now.modules(), ["own", "karaoke"])
        self.assertEqual(now.profiles(), ["caddy", "files"])
        self.assertEqual(
            now.compose_files(),
            ["docker-compose.yml", "mine.yml", "extensions/karaoke/compose.yml"],
        )
        self.assertNotIn("compose pull", self.docker.commands)
        setup, _ = self.setup_with()
        self.assertEqual(steps.switch_modules(setup, "off", ["karaoke", "files"]), 0)
        self.assertIn(
            "compose --profile files rm --stop --force filebrowser",
            self.docker.commands,
        )
        after = (self.folder / ".env").read_text(encoding="utf-8")
        for line in before.splitlines():
            self.assertIn(line, after)

    def test_the_list(self) -> None:
        setup, person = self.setup_with()
        steps.switch_modules(setup, None, [])
        self.assertIn("[ ] karaoke", person.text)
        self.assertEqual(self.docker.commands, [])

    def test_unknown_names(self) -> None:
        setup, person = self.setup_with()
        self.assertEqual(steps.switch_modules(setup, "on", ["x"]), steps.REFUSED)
        self.assertIn("karaoke, metrics, files", person.text)

    def test_semicolons_become_colons(self) -> None:
        (self.folder / ".env").write_text(
            "COMPOSE_FILE=docker-compose.yml;mine.yml\n", encoding="utf-8"
        )
        project = self.project()
        project.use_compose_file("other.yml", True)
        self.assertEqual(
            project.root.get("COMPOSE_FILE"), "docker-compose.yml:mine.yml:other.yml"
        )


class CollectionTests(WizardCase):
    def setUp(self) -> None:
        super().setUp()
        (self.folder / ".env").write_text("A=1\n", encoding="utf-8")
        self.music = self.folder / "elsewhere"
        self.music.mkdir()
        (self.music / "a.FLAC").write_bytes(b"x" * 10)
        (self.music / "cover.jpg").write_bytes(b"x")
        self.while_it_imports: list[str] = []
        self.docker.on_command = self._look

    def _look(self, line: str) -> None:
        if "app.cli" in line:
            self.while_it_imports = self.project().compose_files()

    def test_the_folder_is_there_only_while_it_imports(self) -> None:
        setup, person = self.setup_with()
        code = steps.import_folder(setup, str(self.music), ["--yes"])
        self.assertEqual(code, 0, person.text)
        self.assertEqual(
            self.while_it_imports, ["docker-compose.yml", "compose.collection.yml"]
        )
        now = self.project()
        self.assertEqual(now.compose_files(), ["docker-compose.yml"])
        self.assertEqual(now.root.get("COLLECTION_DIR"), self.music.as_posix())
        up = "compose up -d --wait backend"
        self.assertEqual(self.docker.commands[2], up)
        self.assertTrue(
            self.docker.commands[3].endswith("app.cli import /collection --yes")
        )
        self.assertEqual(self.docker.commands[4], up)

    def test_a_relative_folder_is_that_of_the_caller(self) -> None:
        setup, _ = self.setup_with()
        with mock.patch.dict(os.environ, {"OWNIFY_FROM": str(self.folder)}):
            self.assertEqual(steps.import_folder(setup, "elsewhere", []), 0)

    def test_folders_that_cannot_be_imported(self) -> None:
        library = self.folder / "data" / "music" / "Artist"
        library.mkdir(parents=True)
        empty = self.folder / "empty"
        empty.mkdir()
        for folder in (library, self.folder, empty, self.folder / "missing"):
            with self.subTest(folder=folder):
                setup, _ = self.setup_with()
                self.assertEqual(steps.import_folder(setup, str(folder), []), 2)
                self.assertNotIn("up", " ".join(self.docker.commands).split())

    def test_a_file_that_is_gone_is_not_counted(self) -> None:
        real = Path.stat

        def stat(path: Path, **options: bool) -> os.stat_result:
            if path.name == "gone.mp3":
                raise FileNotFoundError(path)
            return real(path, **options)

        (self.music / "gone.mp3").write_bytes(b"x" * 5)
        with mock.patch.object(Path, "stat", stat):
            self.assertEqual(collection.size_of(self.music), (1, 10))

    def test_no_room(self) -> None:
        setup, person = self.setup_with()
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=5)):
            self.assertEqual(steps.import_folder(setup, str(self.music), []), 2)
        self.assertIn("too small", person.text)

    def test_the_folder_goes_when_the_backend_does_not_start(self) -> None:
        self.docker.failing = ("compose up",)
        setup, _ = self.setup_with()
        self.assertEqual(steps.import_folder(setup, str(self.music), []), 1)
        self.assertEqual(self.project().compose_files(), ["docker-compose.yml"])
