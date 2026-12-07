# -*- coding: utf-8 -*-
"""Kozie Next's player Audio and Subtitles lists (tracks.py), on the tracks Kodi 21 reported
for the many-track test video."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import text, tracks  # noqa: E402

WORDS = {k: text.STRINGS["tracks_" + k][1] for k in tracks.WORD_KEYS}
NAMES = {"eng": "English", "kor": "Korean", "spa": "Spanish", "fre": "French", "ger": "German",
         "por": "Portuguese", "jpn": "Japanese"}
LANG = NAMES.get

AUDIO = [
    {"index": 0, "language": "eng", "name": "English 2.0 - AAC-LC stereo", "channels": 2, "isimpaired": False},
    {"index": 1, "language": "kor", "name": "Korean 2.0 - AAC-LC mono", "channels": 1, "isimpaired": False},
    {"index": 2, "language": "eng", "name": "English 5.1 Surround - AAC-LC 5.1", "channels": 6, "isimpaired": False},
    {"index": 3, "language": "spa", "name": "Spanish (Latin America) Dub - AAC-LC mono", "channels": 1, "isimpaired": False},
    {"index": 4, "language": "eng", "name": "Director's Commentary with the Cast, Crew and Composer Recorded 2024 - AAC-LC mono",
     "channels": 1, "isimpaired": False},
]
SUBS = [
    {"index": 0, "language": "eng", "name": "", "isforced": False, "isimpaired": False},
    {"index": 1, "language": "eng", "name": "English SDH", "isforced": False, "isimpaired": False},
    {"index": 2, "language": "fre", "name": "Forced", "isforced": False, "isimpaired": False},
    {"index": 3, "language": "por", "name": "Portuguese (Brazil) full subtitles with signs and songs", "isforced": False, "isimpaired": False},
    {"index": 4, "language": "", "name": "", "isforced": False, "isimpaired": False},
]


class AudioRows(unittest.TestCase):
    def setUp(self):
        props = {"audiostreams": AUDIO, "currentaudiostream": AUDIO[2]}
        self.all_rows = tracks.rows("audio", props, LANG, WORDS)
        self.rows = [r for r in self.all_rows if r["action"] == "audio"]   # the tracks

    def test_names_and_notes(self):
        got = [(r["label"], r["label2"]) for r in self.rows]
        self.assertEqual(got, [
            ("English", "Stereo"),
            ("Korean", "Mono"),
            ("English", "5.1"),
            ("Spanish (Latin America)", "Mono"),
            ("English", "Commentary  •  Mono"),          # what it is before how it sounds
        ])

    def test_ends_with_kodis_audio_options(self):
        # 2.6: Audio is always on screen; its list ends with Kodi's audio options.
        last = self.all_rows[-1]
        self.assertEqual((last["action"], last["label"]), ("audiosettings", "Audio settings"))
        self.assertFalse(last["current"])
        self.assertEqual(tracks.GLYPHS["audiosettings"], "\uf1de")

    def test_one_tick_on_the_playing_track(self):
        self.assertEqual([r["current"] for r in self.rows], [False, False, True, False, False])

    def test_switch(self):
        self.assertEqual(tracks.switch(self.rows[4], 1), ("Player.SetAudioStream", {"playerid": 1, "stream": 4}))


class SubtitleRows(unittest.TestCase):
    def rows(self, enabled, current=1):
        props = {"subtitles": SUBS, "currentsubtitle": SUBS[current], "subtitleenabled": enabled}
        return tracks.rows("subtitles", props, LANG, WORDS, "Medium")

    def test_off_first_find_next_size_last(self):
        rows = self.rows(True)
        self.assertEqual([r["action"] for r in rows[:2]], ["off", "search"])
        self.assertEqual((rows[1]["label"], rows[1]["label2"]), ("Find subtitles", "Search online"))
        self.assertEqual((rows[-1]["label"], rows[-1]["label2"], rows[-1]["action"]), ("Subtitle size", "Medium", "size"))

    def test_no_subtitles_find_comes_first_and_opens_there(self):
        rows = tracks.rows("subtitles", {"subtitles": [], "subtitleenabled": False}, LANG, WORDS, "Medium")
        self.assertEqual([r["action"] for r in rows], ["search", "off", "size"])
        self.assertEqual(tracks.first_row(rows), 0)

    def test_opens_on_the_track_in_use(self):
        self.assertEqual(tracks.first_row(self.rows(True)), 3)
        self.assertEqual(tracks.first_row(self.rows(False)), 0)

    def test_names_and_notes(self):
        got = [(r["label"], r["label2"]) for r in self.rows(True)[2:-1]]
        self.assertEqual(got, [("English", ""), ("English", "SDH"), ("French", "Forced"),
                               ("Portuguese (Brazil)", ""), ("Track 5", "")])

    def test_tick_follows_subtitles_on_or_off(self):
        self.assertEqual([r["current"] for r in self.rows(True)], [False, False, False, True, False, False, False, False])
        self.assertEqual([r["current"] for r in self.rows(False)], [True, False, False, False, False, False, False, False])

    def test_switches(self):
        rows = self.rows(True)
        self.assertEqual(tracks.switch(rows[0], 1), ("Player.SetSubtitle", {"playerid": 1, "subtitle": "off"}))
        self.assertEqual(tracks.switch(rows[4], 1), ("Player.SetSubtitle", {"playerid": 1, "subtitle": 2, "enable": True}))
        self.assertEqual(tracks.switch(rows[1], 1), (None, None))
        self.assertEqual(tracks.switch(rows[-1], 1), (None, None))


class NextEpisode(unittest.TestCase):
    def test_next_in_the_season(self):
        self.assertEqual(tracks.next_target(2, 3, [1, 2, 3, 4], [1, 2, 3]), (2, 4))

    def test_skips_a_missing_number(self):
        self.assertEqual(tracks.next_target(1, 3, [1, 2, 3, 5], [1]), (1, 5))

    def test_last_of_a_season_runs_on(self):
        self.assertEqual(tracks.next_target(2, 4, [1, 2, 3, 4], [0, 1, 2, 3]), (3, 1))

    def test_last_of_the_show(self):
        self.assertIsNone(tracks.next_target(3, 8, [7, 8], [0, 1, 2, 3]))

    def test_specials_stay_specials(self):
        self.assertIsNone(tracks.next_target(0, 2, [1, 2], [0, 1, 2]))

    def test_best_guess_when_lookups_fail(self):
        self.assertEqual(tracks.next_target(1, 9, [], []), (1, 10))

    def test_play_path(self):
        self.assertEqual(tracks.play_path("1399", "Game of Thrones", 2, 1),
                         "plugin://plugin.video.themoviedb.helper/?info=play&tmdb_type=tv&tmdb_id=1399&season=2&episode=1")
        self.assertIn("query=Doctor%20Who&season=1&episode=2", tracks.play_path("", "Doctor Who", 1, 2))

    def test_plain_name(self):
        self.assertEqual(tracks.plain_name("The.Last.Ride_2024.mkv"), "The Last Ride 2024")
        self.assertEqual(tracks.plain_name("Movie.mkv"), "Movie")
        self.assertEqual(tracks.plain_name("Mr. Robot"), "")      # a real title stays as it is
        self.assertEqual(tracks.plain_name(""), "")

    def test_next_with_nothing_playing(self):
        self.assertFalse(tracks.open_picker("next"))


class Words(unittest.TestCase):
    def test_channels(self):
        self.assertEqual(tracks.channel_note(8, WORDS), "7.1")
        self.assertEqual(tracks.channel_note(3, WORDS), "3 channels")
        self.assertEqual(tracks.channel_note(None, WORDS), "")

    def test_region_not_repeated(self):
        self.assertEqual(tracks.track_label({"language": "eng", "name": "English (English)"}, 1, LANG, WORDS), "English")

    def test_only_known_kinds_open(self):
        self.assertFalse(tracks.open_picker("video"))


if __name__ == "__main__":
    unittest.main()
