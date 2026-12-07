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
        self.assertEqual(len(out), homerows.SLOTS * 6)   # Label, 3 shapes, Plays, Personal (2.8)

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


from unittest import mock  # noqa: E402
import tempfile  # noqa: E402
from resources.lib import kodi  # noqa: E402


class SkinStrings(unittest.TestCase):
    """2.5.3: a row save waits for Kodi, and a forced pass sets every string again."""

    def test_waits_for_kodi(self):
        with mock.patch.object(kodi, "get_skin_string", return_value="old"), \
                mock.patch.object(kodi.xbmc, "executebuiltin") as run:
            self.assertTrue(kodi.set_skin_string("Kozie.Home.1.Wide", ""))
        run.assert_called_once_with("Skin.Reset(Kozie.Home.1.Wide)", True)

    def test_skips_when_same_unless_forced(self):
        with mock.patch.object(kodi, "get_skin_string", return_value="x"), \
                mock.patch.object(kodi.xbmc, "executebuiltin") as run:
            self.assertFalse(kodi.set_skin_string("Kozie.Home.1.Label", "x"))
            run.assert_not_called()
            self.assertTrue(kodi.set_skin_string("Kozie.Home.1.Label", "x", force=True))
            run.assert_called_once()


class LoadDefaults(unittest.TestCase):
    """Kozie Settings > Home rows > Load default rows."""

    def test_every_page_back_to_kozies_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            for _, filename in homerows.PAGES:   # her own rows before
                with open(os.path.join(tmp, filename), "w", encoding="utf-8") as f:
                    f.write("[]")
            with mock.patch.object(homerows.xbmcvfs, "translatePath", return_value=tmp), \
                    mock.patch.object(homerows.kodi, "cond", return_value=False), \
                    mock.patch.object(homerows, "default_rows",
                                      side_effect=lambda page: [row(page + " row", "info=popular&tmdb_type=movie", "Poster")]), \
                    mock.patch.object(homerows, "publish_all") as publish:
                self.assertTrue(homerows.load_defaults())
                for page, filename in homerows.PAGES:
                    saved = traktlists._load_rows(os.path.join(tmp, filename))
                    self.assertEqual([r["label"] for r in saved], [page + " row"])
                    self.assertTrue(os.path.exists(os.path.join(tmp, filename + ".before")))
            publish.assert_called_once_with(force=True)


import datetime  # noqa: E402


class ReadyOnly(unittest.TestCase):
    """Only movies you can watch now (2.6.0)."""
    DAY = "2026-10-22"

    def test_cutoff_is_45_days_back(self):
        self.assertEqual(homerows.cutoff(datetime.date(2026, 12, 6)), "2026-10-22")

    def test_browse_rows_filtered_cinemas_swapped_coming_soon_dropped(self):
        rows = [row("Trending Now", "info=trending_week&tmdb_type=movie", "Poster"),
                row("In Cinemas", "info=now_playing&tmdb_type=movie", "Poster"),
                row("Coming Soon", "info=upcoming&tmdb_type=movie", "Poster"),
                row("Trending TV", "info=trending_week&tmdb_type=tv", "Poster")]
        out = homerows.ready_only(rows, "Movies", self.DAY)
        self.assertEqual([r["label"] for r in out], ["Trending Now", "New to Watch at Home", "Trending TV"])
        self.assertIn("with_release_type=4+%2F+5+%2F+6&release_date.lte=t", out[0]["path"])
        self.assertNotIn("region=", out[0]["path"])               # TMDb Helper adds it itself
        self.assertIn("with_release_type=4+%2F+5", out[1]["path"])
        self.assertNotIn("filter_key", out[2]["path"])          # TV untouched
        for r in out:
            self.assertTrue(traktlists.safe_path(traktlists._base(r["path"])))

    def test_my_list_keeps_unreleased_in_coming_soon(self):
        rows = [row("Movies on My List", "info=sync_watchlist&tmdb_type=movie", "Poster"),
                row("Shows on My List", "info=sync_watchlist&tmdb_type=tv", "Poster")]
        out = homerows.ready_only(rows, "MyList", self.DAY)
        self.assertEqual([r["label"] for r in out],
                         ["Movies on My List", "Shows on My List", "Coming Soon on My List"])
        self.assertIn("filter_key=premiered&filter_value=2026-10-22&filter_operator=lt", out[0]["path"])
        self.assertIn("exclude_key=premiered&exclude_value=2026-10-22&exclude_operator=lt", out[2]["path"])

    def test_files_untouched_and_off_publishes_as_is(self):
        rows = [row("In Cinemas", "info=now_playing&tmdb_type=movie", "Poster")]
        homerows.ready_only(rows, "Movies", self.DAY)
        self.assertIn("now_playing", rows[0]["path"])

    def test_defaults_have_no_cinema_rows(self):
        queries = [q for _, q, _ in homerows.DEFAULTS["Movies"]]
        self.assertFalse(any("now_playing" in q or "upcoming" in q for q in queries))
        self.assertTrue(traktlists.safe_path(traktlists.TMDBH + "?" + homerows.NEW_AT_HOME))
