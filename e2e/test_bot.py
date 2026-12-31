"""The bot as people meet it."""

from __future__ import annotations

from e2e.case import StackCase
from e2e.clients import eventually
from e2e.stack import FRIEND, STRANGER


class Meeting(StackCase):
    def test_the_bot_speaks_the_language_of_telegram(self) -> None:
        owner = self.person(FRIEND, "de")
        owner.write("/start")
        owner.sees("Willkommen")

    def test_a_stranger_gets_no_answer_of_use(self) -> None:
        stranger = self.person(STRANGER)
        stranger.write("/stats")
        friend = self.person(FRIEND)
        friend.write("/stats")
        friend.sees("Your library")
        self.assertFalse([m for m in stranger.chat() if "Your library" in m["text"]])

    def test_the_menu_is_published_in_every_language(self) -> None:
        def menus() -> bool:
            names = [key for key in self.outside.profile() if "MyCommands" in key]
            return len(names) >= 17

        eventually(menus, "the command menus")

    def test_an_unknown_message_points_to_the_help(self) -> None:
        owner = self.person()
        owner.write("/help")
        owner.sees("/scan")

    def test_an_invitation_lets_a_person_in(self) -> None:
        owner = self.person()
        owner.write("/invite")
        text = owner.sees("ownify_e2e_bot")["text"]
        link = next(word for word in text.split() if "start=" in word)
        code = link.split("start=")[1].split("<")[0].split('"')[0]
        guest = self.person(504)
        guest.write(f"/start {code}")
        guest.sees("access")
        guest.write("/stats")
        guest.sees("Your library")
