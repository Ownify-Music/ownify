"""The backend dies in the middle of the work and goes on afterwards."""

from __future__ import annotations

from e2e.case import StackCase
from e2e.clients import RefusedError, call, eventually, page


class PowerCut(StackCase):
    def test_lyrics_go_on_after_a_restart(self) -> None:
        self.outside.say("lyrics_delay", 4)
        try:
            self.new_album("Interrupted", "Half Way")
            self.person().write("/scan")
            request = self.request_of("Half Way")
            self.stack.kill("backend")
        finally:
            self.outside.say("lyrics_delay", 0)
        self.stack.resume("backend")
        ended = self.backend.ends(request["request_id"])
        self.assertEqual(ended["status"], "completed")
        self.assertEqual(len(ended["tracks"]), 3)

    def test_the_gateway_finds_containers_that_moved(self) -> None:
        # the first to come back takes the first free address: these three
        # come in another order than on a start, so each gets a neighbour's
        moved = ("navidrome", "backend", "mini_app")
        self.stack.compose("rm", "-sf", *moved, capture=True)
        for service in moved:
            self.stack.resume("--no-deps", service)

        gateway = f"http://127.0.0.1:{self.stack.port('gateway')}"

        def doors() -> bool:
            try:
                call("GET", f"{gateway}/navidrome/rest/ping.view?f=json")
                return bool(
                    self.mini_app().call("GET", "/me")
                ) and '<div id="root">' in page(f"{gateway}/")
            except (OSError, RefusedError):
                return False

        eventually(doors, "the doors behind the gateway")

    def test_the_bot_answers_after_a_restart(self) -> None:
        self.stack.kill("tg_bot")
        owner = self.person()
        owner.write("/stats")
        self.stack.resume("tg_bot")
        owner.sees("Your library")
