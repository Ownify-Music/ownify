"""Signing in outside Telegram: a code from the bot, a browser, a program."""

from __future__ import annotations

import re

from e2e.case import StackCase
from e2e.clients import Person, RefusedError, call, eventually


class Devices(StackCase):
    def _code(self, person: Person) -> str:
        person.write("/devices")
        person.press(person.sees("Devices"), "Add a device")
        text = person.sees("Code for a new device")["text"]
        return re.search(r"[A-Z0-9]{4}-[A-Z0-9]{4}", text)[0]

    def _sign_in(self, browser: str, leave: str) -> Person:
        person = self.person()
        code = self._code(person)
        self.browse(
            "specs/sign-in", code=code, device=f"My {browser}", leave=leave, on=browser
        )
        person.sees(f"My {browser}")
        self.assertNotIn(code, " ".join(message["text"] for message in person.chat()))
        return person

    def test_a_browser_signs_in_and_out(self) -> None:
        person = self._sign_in("chromium", leave="yes")
        person.write("/devices")
        self.assertNotIn("chromium", person.sees("Devices")["text"])

    def test_another_browser_is_put_out_by_the_person(self) -> None:
        person = self._sign_in("firefox", leave="no")
        person.press(person.sees("My firefox"), "not me")
        person.sees("Signed out: My firefox")
        person.write("/devices")
        self.assertNotIn("firefox", person.sees("Devices")["text"])

    def test_a_program_signs_in_with_a_token(self) -> None:
        person = self.person()
        url = f"http://127.0.0.1:{self.stack.port('gateway')}/api/v1/tma"
        body = {"code": self._code(person), "name": "Terminal", "kind": "program"}
        signed_in = call("POST", f"{url}/sign-in", body)
        headers = {"Authorization": f"Bearer {signed_in['token']}"}
        self.assertEqual(
            call("GET", f"{url}/me", None, headers)["user"]["id"], person.id
        )

        # the code is used up, and a session makes no further sessions
        for path, payload, own, status in (
            ("/sign-in", body, {}, 401),
            ("/devices/codes", {}, headers, 403),
        ):
            with self.assertRaises(RefusedError) as refused:
                call("POST", url + path, payload, own)
            self.assertEqual(refused.exception.status, status)

        def ended() -> bool:
            try:
                call("GET", f"{url}/me", None, headers)
            except RefusedError as error:
                return error.status == 401
            return False

        call("POST", f"{url}/sign-out", {}, headers)
        eventually(ended, "the end of the session")

    def test_a_program_hears_how_a_request_ends(self) -> None:
        self.new_album("Heard", "By Its Event")
        self.person().write("/scan")
        heard: list[dict] = []
        with self.mini_app().events() as events:
            for name, data in events:
                if name == "request" and data["status"]:
                    heard.append(data)
                    if data["status"] == "completed":
                        break
        request = self.request_of("By Its Event")
        own = [item["status"] for item in heard if item["id"] == request["request_id"]]
        self.assertEqual((own[0], own[-1]), ("importing", "completed"))
        self.assertTrue(all(item["own"] for item in heard))
