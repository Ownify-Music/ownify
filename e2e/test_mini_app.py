"""The Mini App's calls through the gateway."""

from __future__ import annotations

from e2e.case import StackCase
from e2e.clients import MiniApp, RefusedError, call, eventually, launch_data
from e2e.stack import OWNER, STRANGER


class Gateway(StackCase):
    def test_only_signed_people_of_the_list_come_in(self) -> None:
        self.assertEqual(self.mini_app().call("GET", "/me")["user"]["id"], OWNER)
        with self.assertRaises(RefusedError) as refused:
            self.mini_app(STRANGER).call("GET", "/me")
        self.assertEqual(refused.exception.status, 403)

        forged = MiniApp(self.stack, OWNER)
        forged._headers = {
            "X-Telegram-Init-Data": launch_data(OWNER, token="1000001:forged")
        }
        with self.assertRaises(RefusedError) as refused:
            forged.call("GET", "/me")
        self.assertEqual(refused.exception.status, 401)

    def test_the_inner_api_is_not_public(self) -> None:
        gateway = f"http://127.0.0.1:{self.stack.port('gateway')}"
        with self.assertRaises(RefusedError) as refused:
            call("GET", f"{gateway}/api/v1/stats?telegram_user_id={OWNER}")
        self.assertEqual(refused.exception.status, 404)

    def test_a_password_cannot_be_guessed_from_many_addresses(self) -> None:
        login = f"http://127.0.0.1:{self.stack.port('gateway')}/navidrome/auth/login"

        def guess(number: int, client: str) -> int:
            """``client`` is what a proxy on the host saw; the rest is a claim."""
            claim = f"9.9.9.{number}"
            with self.assertRaises(RefusedError) as refused:
                call(
                    "POST",
                    login,
                    {"username": "e2e", "password": f"guess-{number}"},
                    {
                        "X-Forwarded-For": f"{claim}, {client}",
                        "X-Real-IP": claim,
                        "True-Client-IP": claim,
                    },
                )
            return refused.exception.status

        self.assertEqual(guess(0, "7.7.7.7"), 401)
        self.assertIn(429, [guess(number, "7.7.7.7") for number in range(1, 9)])
        # nobody else is locked out
        self.assertEqual(guess(9, "6.6.6.6"), 401)

    def test_a_scan_from_the_mini_app_fills_the_library(self) -> None:
        self.new_album("From The App", "Tapped")
        app = self.mini_app()
        app.call("POST", "/library/scan")
        self.backend.ends(self.request_of("Tapped")["request_id"])

        def album() -> dict | None:
            found = app.call("GET", "/search-library?q=Tapped")["albums"]
            return found[0] if found else None

        shown = eventually(album, "the album in the Mini App")
        detail = app.call("GET", f"/albums/{shown['id']}")
        self.assertEqual(len(detail["songs"]), 3)


class Browser(StackCase):
    def test_the_pages_work_in_a_browser(self) -> None:
        self.new_album("In A Browser", "Seen On Screen")
        self.person(language="ru").write("/scan")
        self.backend.ends(self.request_of("Seen On Screen")["request_id"])
        eventually(lambda: self.navidrome.album("Seen On Screen"), "the album")
        self.browse("specs/library", album="Seen On Screen")

    def test_a_page_shows_what_happens_meanwhile(self) -> None:
        self.new_album("While Looking", "Told At Once")
        self.browse("specs/live", album="Told At Once")
