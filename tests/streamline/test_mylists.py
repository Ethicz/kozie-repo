# -*- coding: utf-8 -*-
"""Kozie 2.3: My List as rows (mylists.py): what the chooser offers, keeps and adds."""
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import homerows, mylists, traktlists  # noqa: E402

TM = traktlists.TMDBH + "?"
MOVIES = TM + "info=sync_watchlist&tmdb_type=movie"
SHOWS = TM + "info=sync_watchlist&tmdb_type=tv"
LIST_A = TM + "info=trakt_userlist&list_slug=horror&user_slug=jimmy"
LIST_B = TM + "info=trakt_userlist&list_slug=comfort&user_slug=jimmy"
OFFERED = [("Movies on My List", MOVIES, "Poster"), ("Shows on My List", SHOWS, "Poster"),
           ("Horror", LIST_A, "Poster"), ("Comfort", LIST_B, "Poster")]


def row(label, path):
    return {"label": label, "path": path + traktlists.RELOAD, "widget_style": "Poster"}


class Apply(unittest.TestCase):
    def test_kept_rows_keep_their_place_and_name(self):
        rows = [row("Films to watch", MOVIES), row("Shows", SHOWS)]
        out = mylists.apply(rows, OFFERED, [OFFERED[1], OFFERED[0], OFFERED[3]])
        self.assertEqual([r["label"] for r in out], ["Films to watch", "Shows", "Comfort"])

    def test_unticked_rows_go(self):
        rows = [row("Movies on My List", MOVIES), row("Shows on My List", SHOWS), row("Horror", LIST_A)]
        out = mylists.apply(rows, OFFERED, [OFFERED[0]])
        self.assertEqual(mylists.bases(out), [MOVIES])

    def test_rows_added_by_hand_stay(self):
        hand = row("Trending", TM + "info=trending_week&tmdb_type=movie")
        out = mylists.apply([hand], OFFERED, [])
        self.assertEqual(out, [hand])

    def test_no_repeats(self):
        rows = [row("Horror", LIST_A)]
        out = mylists.apply(rows, OFFERED, [OFFERED[2], OFFERED[2]])
        self.assertEqual(mylists.bases(out), [LIST_A])

    def test_unsafe_list_address_never_added(self):
        bad = ("Bad", TM + "info=trakt_userlist&x=$INFO[System.Time]", "Poster")
        out = mylists.apply([], [bad], [bad])
        self.assertEqual(out, [])

    def test_first_fill_adds_her_lists_after_the_watchlist(self):
        rows = [row("Movies on My List", MOVIES), row("Shows on My List", SHOWS)]
        out = mylists.with_own_lists(rows, OFFERED[2:])
        self.assertEqual(mylists.bases(out), [MOVIES, SHOWS, LIST_A, LIST_B])


class Offered(unittest.TestCase):
    def test_watchlist_first_then_her_lists_no_liked(self):
        with mock.patch.object(traktlists, "_folder", return_value=OFFERED[2:]) as folder:
            out = mylists.options()
        # tmdb_type=both: TMDb Helper's Trakt module fails the folder without it (Jimmy's box)
        folder.assert_called_once_with("info=trakt_mylists&tmdb_type=both")
        self.assertEqual([p for _, p, _ in out], [MOVIES, SHOWS, LIST_A, LIST_B])


class Page(unittest.TestCase):
    def test_my_list_is_a_published_page_with_split_defaults(self):
        self.assertIn(("MyList", mylists.MYLIST_FILE), homerows.PAGES)
        made = homerows.default_rows("MyList")
        self.assertEqual(mylists.bases(made), [MOVIES, SHOWS])

    def test_choose_saves_and_publishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, mylists.MYLIST_FILE)
            traktlists.save_rows(path, [row("Movies on My List", MOVIES)])
            with mock.patch.object(traktlists, "page_path", return_value=path), \
                    mock.patch.object(mylists, "options", return_value=OFFERED), \
                    mock.patch.object(mylists, "own_lists", return_value=OFFERED[2:]), \
                    mock.patch.object(mylists, "xbmcgui") as gui, \
                    mock.patch.object(traktlists, "rebuild") as rebuild, \
                    mock.patch.object(mylists.kodi, "notify"):
                pick = gui.Dialog.return_value.multiselect
                pick.return_value = [0, 2]
                self.assertTrue(mylists.choose())
                self.assertEqual(pick.call_args[1]["preselect"], [0])
                self.assertEqual(mylists.bases(mylists.load()), [MOVIES, LIST_A])
            rebuild.assert_called_once()

    def test_choose_cancelled_changes_nothing(self):
        with mock.patch.object(mylists, "options", return_value=OFFERED), \
                mock.patch.object(mylists, "own_lists", return_value=OFFERED[2:]), \
                mock.patch.object(mylists, "load", return_value=[]), \
                mock.patch.object(mylists, "xbmcgui") as gui, \
                mock.patch.object(mylists, "save") as save:
            gui.Dialog.return_value.multiselect.return_value = None
            self.assertFalse(mylists.choose())
        save.assert_not_called()

    def test_count_label(self):
        for n, want in ((0, "No rows"), (1, "1 row"), (4, "4 rows")):
            with mock.patch.object(mylists, "load", return_value=[{}] * n):
                self.assertEqual(mylists.count_label(), want)


if __name__ == "__main__":
    unittest.main()


class Seed(unittest.TestCase):
    """The first fill only counts as done when TMDb Helper answered with her lists."""

    def _run(self, folder_answer, settings, saved=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, mylists.MYLIST_FILE)
            if saved is not None:
                traktlists.save_rows(path, saved)
            a = mock.Mock()
            a.getSettingBool.side_effect = lambda k: settings.get(k, False)
            a.setSettingBool.side_effect = lambda k, v: settings.__setitem__(k, v)
            trakt = mock.Mock(); trakt.connected.return_value = True
            with mock.patch.object(traktlists, "page_path", return_value=path), \
                    mock.patch.object(traktlists, "_folder", return_value=folder_answer), \
                    mock.patch.object(traktlists, "rebuild"), \
                    mock.patch.object(mylists, "addon", return_value=a), \
                    mock.patch.dict("sys.modules", {"resources.lib.trakt": trakt}), \
                    mock.patch("resources.lib.mylists.trakt", trakt, create=True):
                import resources.lib as pkg
                with mock.patch.object(pkg, "trakt", trakt, create=True):
                    ran = mylists.seed_once()
                return ran, settings, mylists.bases(mylists.load())

    def test_no_answer_keeps_watchlist_and_tries_again(self):
        ran, settings, saved = self._run([], {})
        self.assertFalse(ran)
        self.assertFalse(settings.get(mylists.SEEDED, False))
        self.assertEqual(saved, [MOVIES, SHOWS])

    def test_lists_arrive_then_done(self):
        ran, settings, saved = self._run(OFFERED[2:], {})
        self.assertTrue(ran)
        self.assertTrue(settings[mylists.SEEDED])
        self.assertEqual(saved, [MOVIES, SHOWS, LIST_A, LIST_B])

    def test_marked_done_by_mistake_is_redone(self):
        # 2.3.0 set the flag even when nothing came back: the page has no own list, so fill again.
        ran, settings, saved = self._run(OFFERED[2:], {mylists.SEEDED: True},
                                         saved=[row("Movies on My List", MOVIES), row("Shows on My List", SHOWS)])
        self.assertTrue(ran)
        self.assertEqual(saved, [MOVIES, SHOWS, LIST_A, LIST_B])

    def test_her_choice_stands(self):
        ran, _, _ = self._run(OFFERED[2:], {mylists.CHOSEN: True})
        self.assertFalse(ran)


class LateLists(unittest.TestCase):
    def test_chooser_says_when_lists_did_not_load(self):
        with mock.patch.object(mylists, "own_lists", return_value=[]), \
                mock.patch.object(mylists, "load", return_value=[]), \
                mock.patch.object(mylists, "xbmcgui") as gui, \
                mock.patch.object(mylists.kodi, "notify") as notify, \
                mock.patch.object(mylists, "save"):
            gui.Dialog.return_value.multiselect.return_value = None
            mylists.choose()
        notify.assert_called_once()

