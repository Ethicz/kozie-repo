# -*- coding: utf-8 -*-
"""Kozie 1.2 Team B: Home rows, hero and performance (the Shield "No Results" fix)."""
import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
SC = os.path.join(SKIN, "shortcuts")
GEN = os.path.join(SC, "generator", "data")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcvfs" not in sys.modules:  # one stub set for the whole run (other test files hold references)
    kodistubs.install()

from resources.lib import traktlists  # noqa: E402

TMDBH = "plugin://plugin.video.themoviedb.helper/?"
RELOAD = "&reload=$INFO[Window(Home).Property(TMDbHelper.Widgets.Reload)]&widget=true"


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def preset(name):
    return json.loads(read(SC, "presets", "kozie", "skinvariables-shortcut-%s.json" % name))


def include_block(text, name):
    start = text.index('<include name="%s">' % name)
    return text[start:text.index("</include>", start)]


class TraktLabelTests(unittest.TestCase):
    """B6: list names can't break the generated skin XML (all rows "No Results", AF3 #266)."""

    def test_clean_label(self):
        c = traktlists._clean_label
        self.assertEqual(c("<b>K-Dramas</b>"), "bK-Dramas/b")
        self.assertEqual(c("Tom & Jerry"), "Tom & Jerry")
        self.assertEqual(c("[B]Mine[/B] {widget_path} $INFO[System.Time] x"), "Mine widget_path x")
        self.assertEqual(c("a\nb\tc"), "abc")
        self.assertEqual(c(None), "")
        self.assertEqual(len(c("x" * 300)), 80)
        for bad in "<>{}":
            self.assertNotIn(bad, c("a%sb" % bad))

    def test_apply_cleans_and_skips_duplicates(self):
        cw = traktlists.TMDBH + "?info=sync_currentlywatching&tmdb_type=both"
        mine = traktlists.TMDBH + "?info=sync_watchlist&tmdb_type=both"
        rows = [{"label": "Continue Watching", "path": cw + traktlists.RELOAD, "guid": "guid-aaaa"},
                {"label": "Top 10", "path": "p", "guid": "guid-bbbb"}]
        out = traktlists.apply(rows, [("Next Up", cw, "Landscape"), ("My <List>", mine, "Poster")])
        self.assertEqual([r["label"] for r in out], ["Continue Watching", "My List", "Top 10"])
        self.assertTrue(out[1]["guid"].startswith(traktlists.GUID))

    def test_backup_reader(self):
        tmp = tempfile.mkdtemp()
        real = traktlists._backup_path
        traktlists._backup_path = lambda: os.path.join(tmp, traktlists.HOME_FILE)
        try:
            self.assertIsNone(traktlists.load_backup())
            rows = [{"label": "My List", "path": "x", "guid": "guid-kozie12345678"}]
            with open(os.path.join(tmp, traktlists.HOME_FILE), "w", encoding="utf-8") as f:
                json.dump(rows, f)
            self.assertEqual(traktlists.load_backup(), rows)
            with open(os.path.join(tmp, traktlists.HOME_FILE), "w", encoding="utf-8") as f:
                f.write("{not json")
            self.assertIsNone(traktlists.load_backup())
        finally:
            traktlists._backup_path = real


if __name__ == "__main__":
    unittest.main()
