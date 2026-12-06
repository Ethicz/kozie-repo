# -*- coding: utf-8 -*-
"""Kozie Helper 2.7.0: Now Ready to Watch, plain-English play errors, Send recent errors."""
import io
import json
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

from resources.lib import homerows, logview, playcheck, readynotice, traktlists  # noqa: E402

TM = traktlists.TMDBH + "?"


def row(label, query, style="Poster"):
    return {"label": label, "path": TM + query + traktlists.RELOAD, "widget_style": style}


class NowReady(unittest.TestCase):
    DAY = "2026-10-22"

    def test_window_is_two_weeks_before_the_cutoff(self):
        q = homerows.just_ready_query(self.DAY)
        self.assertIn("filter_value=2026-10-22&filter_operator=lt", q)
        self.assertIn("exclude_value=2026-10-08&exclude_operator=lt", q)
        self.assertTrue(traktlists.safe_path(TM + q))

    def test_on_home_after_continue_watching_and_on_now(self):
        rows = [row("Continue Watching", "info=sync_currentlywatching&tmdb_type=both", "Landscape"),
                row("Top 10 TV", "info=trending_day&tmdb_type=tv", "Ranked")]
        out = homerows.ready_only(rows, "Home", self.DAY, signed_in=True)
        self.assertEqual(out[1]["label"], homerows.JUST_READY_LABEL)
        live = {"label": "On now", "path": homerows.LIVE_PATH, "widget_style": "Landscape"}
        out = homerows.ready_only([rows[0], live, rows[1]], "Home", self.DAY, signed_in=True)
        self.assertEqual([r["label"] for r in out][:3], ["Continue Watching", "On now", homerows.JUST_READY_LABEL])

    def test_not_without_trakt_or_off_home(self):
        rows = [row("Continue Watching", "info=sync_currentlywatching&tmdb_type=both", "Landscape")]
        self.assertEqual(len(homerows.ready_only(rows, "Home", self.DAY, signed_in=False)), 1)
        self.assertEqual(len(homerows.ready_only(rows, "Movies", self.DAY, signed_in=True)), 1)

    def test_films_and_message(self):
        files = [{"type": "movie", "label": "Clayface", "file": TM + "info=details&tmdb_id=123"},
                 {"type": "movie", "label": "[B]Hope[/B]", "file": TM + "info=details&tmdb_type=movie"},
                 {"filetype": "directory", "label": "Next page"}]
        self.assertEqual(readynotice.films(files), [("123", "Clayface"), ("Hope", "Hope")])
        self.assertIn("Clayface", readynotice.message(["Clayface"]))
        self.assertIn("2 movies", readynotice.message(["A", "B"]))


class PlayCheck(unittest.TestCase):
    def test_player_files(self):
        self.assertEqual(playcheck.plugins_of({"plugin": "plugin.video.example"}), ["plugin.video.example"])
        self.assertEqual(playcheck.plugins_of({"plugin": ["a.b", "c.d"]}), ["a.b", "c.d"])
        self.assertIsNone(playcheck.plugins_of({"plugin": "a.b", "disabled": "true"}))
        self.assertIsNone(playcheck.plugins_of({}))
        self.assertIsNone(playcheck.plugins_of({"plugin": "bad)id"}))   # never reaches a condition
        self.assertIsNone(playcheck.plugins_of([]))
        for never in ("xbmc.core", "plugin.video.imdb.trailers", "plugin.video.youtube"):
            self.assertIsNone(playcheck.plugins_of({"plugin": never}))


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Send(unittest.TestCase):
    def test_upload_returns_the_code(self):
        sent = {}

        def opener(req, timeout):
            sent["url"], sent["body"] = req.full_url, req.data
            return _Resp(json.dumps({"key": "doqokuxiqa"}).encode())
        self.assertEqual(logview.upload("hello", opener), "doqokuxiqa")
        self.assertEqual(sent["url"], "https://paste.kodi.tv/documents")
        self.assertEqual(sent["body"], b"hello")

    def test_bad_answers_give_nothing(self):
        self.assertEqual(logview.upload("x", lambda req, timeout: _Resp(b"<html>")), "")
        self.assertEqual(logview.upload("x", lambda req, timeout: _Resp(b'{"key":"../evil"}')), "")

        def down(req, timeout):
            raise OSError("offline")
        self.assertEqual(logview.upload("x", down), "")

    def test_plain_text_has_no_kodi_tags(self):
        text = logview.plain([("10:00:00", "error", "boom")])
        self.assertEqual(text, "10:00:00  ERROR\nboom")


if __name__ == "__main__":
    unittest.main()


class NewPerson(unittest.TestCase):
    def test_own_lists_leave_generic_rows_stay(self):
        rows = [row("Movies on My List", "info=sync_watchlist&tmdb_type=movie"),
                row("Aurora Movies", "info=trakt_userlist&list_slug=aurora&user_slug=ethicz"),
                row("Trending", "info=trending_week&tmdb_type=movie")]
        self.assertEqual([r["label"] for r in homerows.without_own_lists(rows)],
                         ["Movies on My List", "Trending"])
