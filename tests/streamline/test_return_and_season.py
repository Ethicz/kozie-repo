# -*- coding: utf-8 -*-
"""Kozie 2.1: Stop brings her back to the page she played from (returnto.py), and the season
page's opening guard and empty-season wording (seasonpage.py)."""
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

from resources.lib import returnto, seasonpage  # noqa: E402

TITLE = "RunScript(script.streamline.helper,action=title,type=tv,id=1399)"


class ReturnTo(unittest.TestCase):
    def test_armed_only_with_a_page_open(self):
        self.assertEqual(returnto.armed("title|tv|1399", True), ("title", "tv", "1399"))
        self.assertIsNone(returnto.armed("title|tv|1399", False))    # left over: played from Home

    def test_bad_values_are_ignored(self):
        for value in ("", "title|tv", "title|show|1399", "title|tv|13x9", "season|1399|", "film|movie|5"):
            with self.subTest(value=value):
                self.assertIsNone(returnto.armed(value, True))

    def test_stop_reopens_the_title(self):
        self.assertEqual(returnto.command(("title", "tv", "1399"), stopped=True), TITLE)

    def test_playing_to_the_end_does_not(self):
        self.assertIsNone(returnto.command(("title", "tv", "1399"), stopped=False))
        self.assertIsNone(returnto.command(("season", "1399", "2"), stopped=False))
        self.assertIsNone(returnto.command(None, stopped=True))

    def test_a_trailer_goes_back_either_way(self):
        target = ("trailer", "movie", "550")
        want = "RunScript(script.streamline.helper,action=title,type=movie,id=550)"
        self.assertEqual(returnto.command(target, stopped=True), want)
        self.assertEqual(returnto.command(target, stopped=False), want)

    def test_season(self):
        self.assertEqual(returnto.command(("season", "1399", "2"), stopped=True),
                         "RunScript(script.streamline.helper,action=season,id=1399,season=2)")


class SeasonPageOpening(unittest.TestCase):
    def test_second_ok_while_opening_is_ignored(self):
        self.assertTrue(seasonpage.already_opening("1000.0", 1003.0))
        self.assertFalse(seasonpage.already_opening("1000.0", 1000.0 + seasonpage.OPENING_FOR + 1))
        self.assertFalse(seasonpage.already_opening("", 1000.0))
        self.assertFalse(seasonpage.already_opening("junk", 1000.0))

    def test_empty_and_failed_seasons_say_so(self):
        self.assertEqual(seasonpage.note_for([{"episode": 1}]), "")
        self.assertEqual(seasonpage.note_for([]), seasonpage.t("season_empty"))
        self.assertEqual(seasonpage.note_for(None), seasonpage.t("season_failed"))

    def test_show_name_and_pictures_come_from_the_page_underneath(self):
        labels = {"ListItem.TVShowTitle": "", "ListItem.Title": "Dark",
                  "ListItem.Art(clearlogo)": "logo.png", "ListItem.Art(fanart)": "",
                  "ListItem.Art(tvshow.fanart)": "fan.jpg"}
        show = seasonpage.show_from_page(lambda key: labels.get(key, ""))
        self.assertEqual(show["title"], "Dark")
        self.assertEqual(show["art"], {"clearlogo": "logo.png", "fanart": "fan.jpg"})


if __name__ == "__main__":
    unittest.main()
