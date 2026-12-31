"""Music somebody puts into the folder becomes a finished album."""

from __future__ import annotations

import unittest

from e2e.case import TITLES, StackCase
from e2e.clients import eventually


class NewMusic(StackCase):
    def test_a_scan_finishes_an_album(self) -> None:
        """/scan → lyrics, translation, loudness → the player has it all."""
        folder = self.new_album("Morning Choir", "Quiet River")
        owner = self.person(language="ru")
        owner.write("/scan")
        owner.sees("Quiet River")
        request = self.backend.ends(self.request_of("Quiet River")["request_id"])

        self.assertEqual(request["status"], "completed")
        self.assertEqual([t["title"] for t in request["tracks"]], TITLES)
        card = owner.sees("3")
        self.assertIn("Morning Choir", card["text"])

        files = self.outside.files(folder)
        self.assertEqual(sum(name.endswith(".flac") for name in files), 3)
        lyrics = [name for name in files if name.endswith(".ttml")]
        self.assertEqual(len(lyrics), 3, files)
        words = self.outside.text(f"{folder}/{lyrics[0]}")
        self.assertIn("Утро приходит через тихую реку", words)
        self.assertIn('begin="00:01.000"', words)

        tags = eventually(lambda: self._gain(folder), "ReplayGain in the file")
        self.assertIn("replaygain_album_gain", tags)

        album = eventually(lambda: self.navidrome.album("Quiet River"), "the album")
        self.assertEqual([song["title"] for song in album["song"]], TITLES)

    def _gain(self, folder: str) -> dict | None:
        tags = self.outside.tags(f"{folder}/01 - {TITLES[0]}.flac")
        return tags if "replaygain_track_gain" in tags else None

    def test_a_second_scan_finds_nothing(self) -> None:
        self.new_album("Second Look", "Once Only")
        owner = self.person()
        owner.write("/scan")
        self.backend.ends(self.request_of("Once Only")["request_id"])
        owner.write("/scan")
        owner.sees("nothing new")

    def test_other_formats_are_measured_too(self) -> None:
        folder = self.new_album("Compressed", "Three Letters", "mp3")
        self.person().write("/scan")
        request = self.backend.ends(self.request_of("Three Letters")["request_id"])
        self.assertEqual(request["status"], "completed")

        def gain() -> bool:
            tags = self.outside.tags(f"{folder}/01 - {TITLES[0]}.mp3")
            return any("replaygain_track_gain" in key for key in tags)

        eventually(gain, "ReplayGain in the MP3")


class Lyrics(StackCase):
    def test_a_song_nobody_has_words_for(self) -> None:
        self.outside.say("songs_without_lyrics", ["Wordless"])
        self.new_album("Wordless", "Instrumentals")
        self.person().write("/scan")
        request = self.backend.ends(self.request_of("Instrumentals")["request_id"])
        self.assertEqual({t["lyrics_status"] for t in request["tracks"]}, {"not_found"})

    def test_a_silent_language_model_leaves_the_original(self) -> None:
        self.outside.say("llm_status", 400)
        try:
            folder = self.new_album("No Translator", "Original Words")
            self.person(language="ru").write("/scan")
            request = self.request_of("Original Words")
            ended = self.backend.ends(request["request_id"])
        finally:
            self.outside.say("llm_status", None)
        self.assertEqual({t["lyrics_status"] for t in ended["tracks"]}, {"failed"})
        self.assertEqual(ended["status"], "completed_partial")
        self.assertTrue(self.outside.files(folder))


if __name__ == "__main__":
    unittest.main()
