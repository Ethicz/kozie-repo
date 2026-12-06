# -*- coding: utf-8 -*-
"""Kozie 2.5: Live TV (pvrlive.py, and Live TV's "On now" row in homerows)."""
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

from resources.lib import homerows, pvrlive, traktlists  # noqa: E402

TM = traktlists.TMDBH + "?"
CONTINUE = {"label": "Continue Watching", "path": TM + "info=sync_currentlywatching&tmdb_type=both" + traktlists.RELOAD,
            "widget_style": "Landscape"}
TRENDING = {"label": "Trending Now", "path": TM + "info=trending_week&tmdb_type=movie" + traktlists.RELOAD,
            "widget_style": "Poster"}


class Capabilities(unittest.TestCase):
    def test_iptv_records_but_cannot_schedule(self):
        clients = [{"addonid": "pvr.iptvsimple", "supportsrecordings": True, "supportstimers": False}]
        self.assertEqual(pvrlive.capabilities(clients), (False, True))

    def test_no_source_nothing(self):
        self.assertEqual(pvrlive.capabilities([]), (False, False))

    def test_any_source_that_schedules(self):
        clients = [{"supportstimers": False}, {"supportstimers": True, "supportsrecordings": True}]
        self.assertEqual(pvrlive.capabilities(clients), (True, True))


class OnNowRow(unittest.TestCase):
    def test_goes_after_the_first_row_once(self):
        rows, added = pvrlive.with_live_row([CONTINUE, TRENDING])
        self.assertTrue(added)
        self.assertEqual([r["label"] for r in rows], ["Continue Watching", "On now", "Trending Now"])
        again, added = pvrlive.with_live_row(rows)
        self.assertFalse(added)
        self.assertEqual(len(again), 3)

    def test_first_on_an_empty_page(self):
        rows, added = pvrlive.with_live_row([])
        self.assertTrue(added)
        self.assertEqual(rows[0]["path"], pvrlive.LIVE_PATH)

    def test_slot_takes_kodis_address_raw_and_plays(self):
        out = dict(homerows.slots([CONTINUE, pvrlive.live_row()]))
        self.assertEqual(out["2.Wide"], "pvr://channels/tv/*")
        self.assertEqual(out["2.Poster"], "")
        self.assertEqual(out["2.Plays"], "true")
        self.assertEqual(homerows.LIVE_PATH, pvrlive.LIVE_PATH)

    def test_other_kodi_addresses_still_refused(self):
        odd = {"label": "Odd", "path": "pvr://channels/tv/News", "widget_style": "Landscape"}
        out = dict(homerows.slots([odd]))
        self.assertEqual(out["1.Label"], "")

    def test_setup_adds_the_row_and_publishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "home.json")
            traktlists.save_rows(path, [CONTINUE, TRENDING])
            with mock.patch.object(pvrlive, "has_channels", return_value=True), \
                    mock.patch.object(pvrlive.kodi, "jsonrpc") as rpc, \
                    mock.patch.object(traktlists, "page_path", return_value=path), \
                    mock.patch.object(homerows, "publish_all") as publish:
                self.assertTrue(pvrlive.setup_once())
            rpc.assert_called_once_with("Settings.SetSettingValue",
                                        {"setting": "pvrplayback.confirmchannelswitch", "value": False})
            publish.assert_called_once()
            saved = traktlists._load_rows(path)
            self.assertEqual(saved[1]["path"], pvrlive.LIVE_PATH)

    def test_setup_waits_for_channels(self):
        with mock.patch.object(pvrlive, "has_channels", return_value=False):
            self.assertFalse(pvrlive.setup_once())


class Banner(unittest.TestCase):
    def test_only_for_live_tv(self):
        with mock.patch.object(pvrlive.kodi, "cond", return_value=False), \
                mock.patch.object(pvrlive.kodi, "builtin") as builtin:
            self.assertFalse(pvrlive.banner())
        builtin.assert_not_called()

    def test_sets_and_clears_in_a_few_seconds(self):
        with mock.patch.object(pvrlive.kodi, "cond", return_value=True), \
                mock.patch.object(pvrlive.kodi, "builtin") as builtin:
            self.assertTrue(pvrlive.banner())
        self.assertIn("AlarmClock(KozieLiveBanner,ClearProperty(Kozie.Live.Banner,home),00:05,silent)",
                      [c.args[0] for c in builtin.call_args_list])


if __name__ == "__main__":
    unittest.main()
