# -*- coding: utf-8 -*-
"""Language flags (flags.py): the country shown beside a language in the player's lists."""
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

from resources.lib import flags, text, tracks  # noqa: E402

TWO = {"eng": "en", "spa": "es", "por": "pt", "kor": "ko", "fre": "fr", "fra": "fr", "chi": "zh"}.get


class Country(unittest.TestCase):
    def test_language_defaults(self):
        self.assertEqual(flags.country("eng", "", TWO), "us")
        self.assertEqual(flags.country("kor", "", TWO), "kr")
        self.assertEqual(flags.country("es"), "es")

    def test_region_in_the_track_name_wins(self):
        self.assertEqual(flags.country("spa", "Spanish (Latin America) Dub - AAC", TWO), "mx")
        self.assertEqual(flags.country("por", "Portuguese (Brazil)", TWO), "br")
        self.assertEqual(flags.country("eng", "English (UK) SDH", TWO), "gb")
        self.assertEqual(flags.country("fre", "French (Canadian)", TWO), "ca")

    def test_short_words_inside_a_name_do_not_count(self):
        # "us" inside "Thus" or "Bus" must not turn English into a US flag by accident,
        # and "ca" inside "Vocals" must not mean Canada.
        self.assertEqual(flags.country("fre", "Vocals and Bus", TWO), "fr")

    def test_tags_and_kodi_codes(self):
        self.assertEqual(flags.country("pt-BR"), "br")
        self.assertEqual(flags.country("es-419"), "mx")
        self.assertEqual(flags.country("zh_TW"), "tw")
        self.assertEqual(flags.country("pob"), "br")

    def test_unknown_has_no_flag(self):
        for code in ("", "und", "xx", None):
            self.assertEqual(flags.country(code, "", TWO), "")

    def test_countries_are_two_letters(self):
        for c in flags.countries():
            self.assertRegex(c, r"^[a-z]{2}$")


class TrackRows(unittest.TestCase):
    def test_rows_carry_flags(self):
        words = {k: text.STRINGS["tracks_" + k][1] for k in tracks.WORD_KEYS}
        props = {"audiostreams": [{"index": 0, "language": "spa", "name": "Spanish (Latin America)", "channels": 2}],
                 "currentaudiostream": {"index": 0}}
        rows = tracks.rows("audio", props, {"spa": "Spanish"}.get, words,
                           flag_of=lambda s: flags.country(s.get("language"), s.get("name"), TWO))
        self.assertEqual(rows[0]["flag"], "mx")

    def test_find_off_and_size_have_none(self):
        words = {k: text.STRINGS["tracks_" + k][1] for k in tracks.WORD_KEYS}
        rows = tracks.rows("subtitles", {"subtitles": []}, {}.get, words, "Medium",
                           flag_of=lambda s: "us")
        self.assertEqual([r["flag"] for r in rows], ["", "", ""])   # Find subtitles, Off, size


if __name__ == "__main__":
    unittest.main()
