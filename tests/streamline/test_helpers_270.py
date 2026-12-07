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


class FasterPages(unittest.TestCase):
    """2.8: only rows that follow what's watched reload after a video."""

    def test_personal_rows(self):
        for q in ("info=sync_currentlywatching&tmdb_type=both", "info=sync_watchlist&tmdb_type=movie",
                  "info=trakt_userlist&list_slug=a&user_slug=b", "info=sync_nextepisodes&tmdb_type=tv"):
            self.assertTrue(homerows.personal(TM + q), q)
        for q in ("info=trending_week&tmdb_type=movie", "info=popular&tmdb_type=tv",
                  "info=discover&tmdb_type=movie&with_release_type=4+%2F+5", "info=genres&tmdb_type=movie"):
            self.assertFalse(homerows.personal(TM + q), q)
        self.assertFalse(homerows.personal(homerows.LIVE_PATH))
        self.assertTrue(homerows.personal("videodb://movies/titles/"))

    def test_slots_mark_personal_rows(self):
        out = dict(homerows.slots([row("CW", "info=sync_currentlywatching&tmdb_type=both", "Landscape"),
                                   row("Trending", "info=trending_week&tmdb_type=movie")]))
        self.assertEqual(out["1.Personal"], "true")
        self.assertEqual(out["2.Personal"], "")
        self.assertEqual(out["3.Personal"], "")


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


from resources.lib import avatars  # noqa: E402


class Avatars(unittest.TestCase):
    """2.8: profile pictures."""

    def test_names_in_picker_order(self):
        xml = ("<profiles><profile><id>0</id><name>Master user</name></profile>"
               "<profile><id>1</id><name>Mom</name></profile><profile><id>2</id><name>Kid</name></profile></profiles>")
        self.assertEqual(avatars.profile_names(xml), ["Master user", "Mom", "Kid"])

    def test_by_index_only_those_with_a_picture(self):
        got = avatars.by_index(["Master user", "Mom", "Kid"], {"Kid": "k.png", "Mom": "m.png", "Gone": "x"})
        self.assertEqual(got, {2: "m.png", 3: "k.png"})

    def test_main_skin_settings_written(self):
        start = ('<settings><setting id="kozie.preset17" type="bool">true</setting>'
                 '<setting id="kozie.avatar.2" type="string">old.png</setting></settings>')
        out = avatars.write_master_skin(start, {1: "a.png"}, limit=3)
        import xml.etree.ElementTree as ET
        vals = {s.get("id"): (s.text or "") for s in ET.fromstring(out).iter("setting")}
        self.assertEqual(vals["kozie.preset17"], "true")
        self.assertEqual(vals["kozie.avatar.1"], "a.png")
        self.assertEqual(vals["kozie.avatar.2"], "")
        self.assertEqual(vals["kozie.avatar.3"], "")

    def test_only_kozies_own_photos_are_ever_deleted(self):
        from unittest import mock
        deleted = []
        with mock.patch.object(avatars.xbmcvfs, "delete", deleted.append, create=True):
            avatars._forget_photo(avatars.BUILT_IN + "cat.png")
            avatars._forget_photo("/storage/emulated/0/DCIM/me.jpg")
            avatars._forget_photo(avatars.STORE + "mom-1.jpg")
        self.assertEqual(deleted, [avatars.STORE + "mom-1.jpg"])
