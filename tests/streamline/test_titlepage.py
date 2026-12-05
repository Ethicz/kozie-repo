# -*- coding: utf-8 -*-
"""Kozie Next's title page opened from another title page (titlepage.py)."""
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

from resources.lib import titlepage  # noqa: E402


class TitlePageTests(unittest.TestCase):
    def test_types(self):
        self.assertEqual(titlepage.tmdb_type("movie"), "movie")
        self.assertEqual(titlepage.tmdb_type("tvshow"), "tv")
        self.assertEqual(titlepage.tmdb_type(" TVShow "), "tv")
        self.assertIsNone(titlepage.tmdb_type("episode"))      # episodes play, they have no page
        self.assertIsNone(titlepage.tmdb_type(""))

    def test_ids(self):
        self.assertEqual(titlepage.valid_id("550"), "550")
        self.assertIsNone(titlepage.valid_id("550&info=play"))  # nothing gets into the address
        self.assertIsNone(titlepage.valid_id(""))

    def test_addresses(self):
        self.assertEqual(titlepage.details_path("tv", "1396"),
                         "plugin://plugin.video.themoviedb.helper/?info=details&tmdb_type=tv&tmdb_id=1396")
        self.assertTrue(titlepage.seasons_path("1396").endswith("info=seasons&tmdb_type=tv&tmdb_id=1396"))

    def test_season_count_skips_specials(self):
        files = [{"season": 0}, {"season": 1}, {"season": 2}, {"season": -1}, {}]
        self.assertEqual(titlepage.count_seasons(files), 2)

    def test_refuses_bad_input_without_lookups(self):
        self.assertFalse(titlepage.open_title("episode", "1"))
        self.assertFalse(titlepage.open_title("movie", "abc"))


if __name__ == "__main__":
    unittest.main()
