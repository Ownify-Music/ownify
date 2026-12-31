from __future__ import annotations

import tempfile
import threading
import unittest
import unittest.mock
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from installer.server import time_zone
from installer.terminal import Choice
from installer.tests.fakes import Person
from installer.web import UnreachableError, Web


class TerminalTests(unittest.TestCase):
    def test_a_wrong_answer_is_asked_again(self) -> None:
        person = Person({"Port": ["x", "80"]})
        answer = person.terminal().ask(
            "Port", check=lambda text: None if text.isdecimal() else "A number."
        )
        self.assertEqual(answer, "80")
        self.assertIn("! A number.", person.text)

    def test_a_secret_is_never_shown(self) -> None:
        person = Person({})
        self.assertEqual(person.terminal().ask_secret("Key", "hidden"), "hidden")
        self.assertNotIn("hidden", person.text + "".join(person.asked))

    def test_yes_in_two_languages(self) -> None:
        for answer, meant in (("да", True), ("N", False), ("", True)):
            self.assertIs(Person({"?": answer}).terminal().yes("?"), meant)

    def test_several_choices(self) -> None:
        choices = [Choice(key, key) for key in "abc"]
        person = Person({"Numbers": ["1, 3 9", ""]})
        self.assertEqual(person.terminal().choose_some("?", choices, ["a"]), ["c"])


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(404 if self.path == "/none" else 200)
        self.send_header("Set-Cookie", "SID=1")
        self.end_headers()
        self.wfile.write(str(self.headers.get("Cookie")).encode())

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.headers["Content-Type"].encode() + b" " + body)

    def log_message(self, *_: object) -> None:
        pass


class WebTests(unittest.TestCase):
    def setUp(self) -> None:
        server = HTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.web = Web(f"http://127.0.0.1:{server.server_port}", local=True)

    def test_answers_errors_and_cookies(self) -> None:
        self.assertEqual(self.web.get("/").text(), "None")
        self.assertEqual(self.web.get("/").text(), "SID=1")
        self.assertEqual(self.web.get("/none").status, 404)
        self.assertIsNone(self.web.get("/").json())

    def test_json_and_forms(self) -> None:
        self.assertEqual(
            self.web.post("/", {"a": 1}).text(), 'application/json {"a": 1}'
        )
        self.assertTrue(self.web.post("/", form={"a": "ü"}).text().endswith("a=%C3%BC"))

    def test_nobody_there(self) -> None:
        closed = Web("http://127.0.0.1:9/secret", local=True)
        with self.assertRaises(UnreachableError) as caught:
            closed.get("/token")
        self.assertNotIn("token", str(caught.exception))
        self.assertFalse(closed.wait("/", 0, lambda _: None))


class ServerTests(unittest.TestCase):
    def test_the_time_zone_of_this_computer(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertIn(time_zone(root), ("UTC", time_zone()))
            (root / "etc").mkdir()
            (root / "etc/timezone").write_text("Europe/Rome\n", encoding="utf-8")
            with unittest.mock.patch.dict("os.environ", {"TZ": ""}):
                self.assertEqual(time_zone(root), "Europe/Rome")


if __name__ == "__main__":
    unittest.main()
