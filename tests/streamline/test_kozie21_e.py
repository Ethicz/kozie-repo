# -*- coding: utf-8 -*-
"""Kozie 2.1, builder E: Check for updates, My List in one press, Trakt sign-in that finishes
what she asked for, player names, and Back in Kozie Settings."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()
for _name in ("WindowXMLDialog", "ControlList"):
    if not hasattr(sys.modules["xbmcgui"], _name):
        setattr(sys.modules["xbmcgui"], _name, getattr(kodistubs, _name, object))
for _name, _value in (("ACTION_PREVIOUS_MENU", 10), ("ACTION_NAV_BACK", 92)):
    if not hasattr(sys.modules["xbmcgui"], _name):
        setattr(sys.modules["xbmcgui"], _name, _value)

import default  # noqa: E402
from resources.lib import addtolist, hub, menu, suite, tmdbh  # noqa: E402

INDEX = b"""<?xml version="1.0" encoding="UTF-8"?>
<addons>
  <addon id="skin.streamline" name="Kozie" version="2.1.0"/>
  <addon id="script.streamline.helper" name="Kozie Helper" version="2.1.0"/>
  <addon id="repository.kozie" name="Kozie Repository" version="1.4.1"/>
  <addon id="plugin.other" name="Other" version="9.9.9"/>
</addons>"""


class Updates(unittest.TestCase):
    def test_versions_compare_as_numbers(self):
        self.assertGreater(suite.version_key("2.0.10"), suite.version_key("2.0.9"))
        self.assertEqual(suite.version_key("2.1.0"), (2, 1, 0))
        self.assertEqual(suite.version_key(""), (0,))

    def test_index_lists_only_kozie(self):
        found = suite.parse_index(INDEX)
        self.assertEqual(found["skin.streamline"], "2.1.0")
        self.assertNotIn("plugin.other", found)
        self.assertEqual(suite.parse_index(b"not xml"), {})

    def test_outdated_only_when_newer_and_installed(self):
        latest = suite.parse_index(INDEX)
        self.assertEqual(suite.outdated({"skin.streamline": "2.0.5", "repository.kozie": "1.4.1"}, latest),
                         ["skin.streamline"])
        self.assertEqual(suite.outdated({"skin.streamline": "2.1.0"}, latest), [])
        # Kozie Backup isn't installed: never "outdated".
        self.assertEqual(suite.outdated({}, latest), [])

    def test_offline_says_so(self):
        d = mock.MagicMock()
        with mock.patch.object(suite, "latest_versions", return_value=None), \
                mock.patch.object(suite, "installed_versions", return_value={"skin.streamline": "2.1.0"}), \
                mock.patch.object(suite.xbmcgui, "Dialog", return_value=d):
            self.assertEqual(suite.check_updates(), "offline")
        self.assertIn("Couldn't check", d.ok.call_args[0][1])

    def test_up_to_date_names_the_version(self):
        d = mock.MagicMock()
        with mock.patch.object(suite, "latest_versions", return_value={"skin.streamline": "2.1.0"}), \
                mock.patch.object(suite, "installed_versions", return_value={"skin.streamline": "2.1.0"}), \
                mock.patch.object(suite.xbmcgui, "Dialog", return_value=d):
            self.assertEqual(suite.check_updates(), "current")
        self.assertIn("2.1.0", d.ok.call_args[0][1])

    def test_quiet_check_once_a_day(self):
        props = {}
        win = mock.MagicMock()
        win.getProperty.side_effect = lambda k: props.get(k, "")
        win.setProperty.side_effect = lambda k, v: props.__setitem__(k, v)
        with mock.patch.object(suite.xbmcgui, "Window", return_value=win), \
                mock.patch.object(suite.kodi, "cond", return_value=False), \
                mock.patch.object(suite.xbmc, "executebuiltin") as run:
            self.assertTrue(suite.check_quietly_if_due(now=100000))
            self.assertFalse(suite.check_quietly_if_due(now=100000 + 3600))
            self.assertTrue(suite.check_quietly_if_due(now=100000 + suite.DAILY + 1))
        self.assertEqual(run.call_count, 2)


class MyList(unittest.TestCase):
    def test_signed_out_signs_in_then_adds(self):
        with mock.patch.object(menu, "connect_trakt", return_value=True) as signin, \
                mock.patch.object(addtolist.xbmc, "executebuiltin") as run:
            self.assertTrue(addtolist.add_to_my_list("movie", "550"))
        signin.assert_called_once()
        self.assertIn("sync_type=watchlist", run.call_args[0][0])

    def test_sign_in_cancelled_adds_nothing(self):
        with mock.patch.object(menu, "connect_trakt", return_value=False), \
                mock.patch.object(addtolist.xbmc, "executebuiltin") as run:
            self.assertFalse(addtolist.add_to_my_list("movie", "550"))
        run.assert_not_called()

    def test_bad_id_asks_nothing(self):
        with mock.patch.object(menu, "connect_trakt") as signin:
            self.assertFalse(addtolist.add_to_my_list("movie", "x"))
        signin.assert_not_called()

    def test_rail_my_list_opens_after_sign_in(self):
        from resources.lib import mylists
        with mock.patch.object(menu, "connect_trakt", return_value=True), \
                mock.patch.object(mylists, "seed_once", return_value=False) as seed, \
                mock.patch.object(menu.xbmc, "executebuiltin") as run:
            self.assertTrue(menu.open_my_list())
        seed.assert_called_once()
        self.assertEqual(run.call_args[0][0], "ReplaceWindow(1104)")

    def test_new_actions_are_routed(self):
        for name in ("otherlists", "mylist", "updates"):
            self.assertIn(name, default.ACTIONS)


class PlayerNames(unittest.TestCase):
    def test_name_from_the_file_name_when_unreadable(self):
        with mock.patch("xbmcvfs.File", side_effect=OSError, create=True):
            self.assertEqual(tmdbh.player_name("direct.fen.json play_movie"), "Fen")
        self.assertEqual(tmdbh.player_name(""), "")

    def test_odd_paths_are_never_opened(self):
        opened = []
        with mock.patch("xbmcvfs.File", side_effect=lambda p: opened.append(p) or (_ for _ in ()).throw(OSError),
                        create=True):
            tmdbh.player_name("../../secret.json play")
        self.assertEqual(opened, [])

    def test_kodi_tags_are_stripped(self):
        self.assertEqual(tmdbh.KODI_TAGS.sub("", "[COLOR red][B]Fen[/B][/COLOR]"), "Fen")


class Back(unittest.TestCase):
    def _hub(self, focus):
        h = hub.Hub.__new__(hub.Hub)
        h.closed = False
        h.focus = focus
        h.getFocusId = lambda: h.focus
        h.setFocusId = lambda i: setattr(h, "focus", i)
        h.close = lambda: setattr(h, "closed", True)
        return h

    def _action(self, aid):
        a = mock.MagicMock()
        a.getId.return_value = aid
        return a

    def test_back_from_options_goes_to_sections(self):
        h = self._hub(200)
        hub.Hub.onAction(h, self._action(hub.xbmcgui.ACTION_NAV_BACK))
        self.assertEqual((h.focus, h.closed), (100, False))

    def test_back_on_sections_closes(self):
        h = self._hub(100)
        hub.Hub.onAction(h, self._action(hub.xbmcgui.ACTION_NAV_BACK))
        self.assertTrue(h.closed)


if __name__ == "__main__":
    unittest.main()
