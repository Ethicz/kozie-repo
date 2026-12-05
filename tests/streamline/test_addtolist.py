# -*- coding: utf-8 -*-
"""Kozie Next's title page Add to list sheet (addtolist.py)."""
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

import default  # noqa: E402
from resources.lib import addtolist  # noqa: E402


class Command(unittest.TestCase):
    def test_my_list_is_the_watchlist(self):
        self.assertEqual(addtolist.command("watchlist", "movie", "550"),
                         "RunScript(plugin.video.themoviedb.helper,sync_trakt,tmdb_type=movie,tmdb_id=550,sync_type=watchlist)")

    def test_other_lists_for_a_show(self):
        self.assertIn("tmdb_type=tv,tmdb_id=1399,sync_type=userlist", addtolist.command("userlist", "tvshow", "1399"))

    def test_bad_input_does_nothing(self):
        self.assertIsNone(addtolist.command("watchlist", "person", "1"))
        self.assertIsNone(addtolist.command("watchlist", "movie", "abc"))
        self.assertIsNone(addtolist.command("collection", "movie", "550"))

    def test_action_is_routed(self):
        self.assertIn("addtolist", default.ACTIONS)


if __name__ == "__main__":
    unittest.main()
