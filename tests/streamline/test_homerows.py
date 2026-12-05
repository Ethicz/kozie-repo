# -*- coding: utf-8 -*-
"""Kozie 2's rows (homerows.py): what reaches the skin from the row files."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
NEXT = os.path.abspath(os.path.join(HERE, "..", "..", "next"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import homerows, traktlists  # noqa: E402

TM = traktlists.TMDBH + "?"


def row(label, query, style):
    return {"label": label, "path": TM + query + traktlists.RELOAD, "widget_style": style}


class Slots(unittest.TestCase):
    def test_shapes_and_play(self):
        out = dict(homerows.slots([
            row("Continue Watching", "info=sync_currentlywatching&tmdb_type=both", "Landscape"),
            row("Top 10", "info=trending_day&tmdb_type=tv", "Ranked"),
            row("Genres", "info=genres&tmdb_type=movie", "Landscape"),
        ]))
        self.assertEqual(out["1.Wide"], TM + "info=sync_currentlywatching&tmdb_type=both")
        self.assertEqual(out["1.Poster"], "")
        self.assertEqual(out["1.Plays"], "true")
        self.assertEqual(out["2.Poster"], TM + "info=trending_day&tmdb_type=tv")
        self.assertEqual(out["2.Plays"], "")
        self.assertEqual(out["3.Tile"], TM + "info=genres&tmdb_type=movie")
        self.assertEqual(out["4.Label"], "")  # unused rows are emptied

    def test_unsafe_and_library_rows_skipped(self):
        out = dict(homerows.slots([
            {"label": "Albums", "path": "musicdb://recentlyaddedalbums/", "widget_style": "Square"},
            {"label": "Bad", "path": TM + "info=x&$INFO[evil]", "widget_style": "Poster"},
            row("Good", "info=popular&tmdb_type=movie", "Poster"),
        ]))
        self.assertEqual(out["1.Label"], "Good")

    def test_never_more_than_the_skin_has(self):
        rows = [row("R%d" % i, "info=popular&tmdb_type=movie&page=%d" % i, "Poster") for i in range(20)]
        out = homerows.slots(rows)
        self.assertEqual(len([k for k, v in out if k.endswith(".Label") and v]), homerows.SLOTS)
        self.assertEqual(len(out), homerows.SLOTS * 5)

    def test_defaults_are_valid_rows(self):
        for page, _ in homerows.PAGES:
            made = homerows.default_rows(page)
            self.assertEqual(len(made), len(homerows.DEFAULTS[page]), page)

    def test_skin_has_as_many_rows(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("make_slots", os.path.join(NEXT, "tools", "make_slots.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        self.assertEqual(tool.SLOTS, homerows.SLOTS)
        self.assertEqual(tool.PAGES, tuple(p for p, _ in homerows.PAGES))
        self.assertEqual(tool.SHAPES, homerows.SHAPES)


if __name__ == "__main__":
    unittest.main()
