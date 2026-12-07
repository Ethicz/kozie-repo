# -*- coding: utf-8 -*-
"""Kozie Settings screen (Kozie Helper): sections, subtitle options, and no secrets read."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()
for _name in ("WindowXMLDialog", "ControlList"):
    if not hasattr(sys.modules["xbmcgui"], _name):
        setattr(sys.modules["xbmcgui"], _name, getattr(kodistubs, _name, object))

from resources.lib import hub, subtitles, tmdbh, trakt  # noqa: E402  (Kozie Helper)


def _opts(section, a4k=False):
    with mock.patch.object(trakt, "connected", return_value=False), \
            mock.patch.object(tmdbh, "default_player_name", return_value=""), \
            mock.patch.object(subtitles, "a4k_installed", return_value=a4k), \
            mock.patch("resources.lib.appearance.big_text_on", return_value=False), \
            mock.patch("resources.lib.appearance.high_contrast_on", return_value=False), \
            mock.patch("resources.lib.appearance.reduce_motion_on", return_value=False), \
            mock.patch("resources.lib.appearance.cinematic_motion_on", return_value=False):
        with mock.patch.object(hub, "_version", return_value="2.1.0"):
            return hub.options(section)


class HubTests(unittest.TestCase):
    def test_sections(self):
        self.assertEqual([s[0] for s in hub.SECTIONS], ["accounts", "playing", "rows", "look", "more", "kodi"])

    def test_kodi_screens_close_the_hub_first(self):
        # Kodi's own windows open behind a dialog; Jimmy, 5 Dec 2026: "can't get into kodi settings".
        self.assertEqual([o["key"] for o in _opts("kodi")], ["kodi_settings", "power"])
        for key in ("kodi_settings", "addons", "power", "profiles"):
            self.assertIn(key, hub.CLOSE_FIRST)

    def test_pop_up_actions_keep_the_screen_open(self):
        # UI audit P1-13: Manage Kozie and Check for updates are pop-ups over Kozie Settings.
        for key in ("suite", "updates", "pictures", "backup", "subsize", "trakt"):
            self.assertNotIn(key, hub.CLOSE_FIRST)

    def test_more_starts_with_check_for_updates_and_its_version(self):
        more = _opts("more")
        self.assertEqual(more[0]["key"], "updates")
        self.assertTrue(more[0]["value"].startswith("Kozie"))
        self.assertIn("addons", [o["key"] for o in more])

    def test_switches_are_marked_by_a_property_not_words(self):
        look = {o["key"]: o for o in _opts("look")}
        self.assertEqual(look["motion"]["switch"], "off")
        self.assertEqual(look["cinematic"]["switch"], "off")   # 2.2: Slow picture motion, off by default
        self.assertEqual(look["subsize"]["switch"], "")
        self.assertNotIn("sublines", look)   # removed: Kozie keeps 42 characters

    def test_trakt_lists_ask_to_sign_in_first(self):
        rows = {o["key"]: o for o in _opts("rows")}
        self.assertEqual(rows["lists"]["value"], "Sign in first")

    def test_every_section_has_options(self):
        for key, *_ in hub.SECTIONS:
            self.assertTrue(_opts(key), key)

    def test_accounts_is_trakt_and_profiles(self):
        self.assertEqual([o["key"] for o in _opts("accounts")], ["trakt", "profiles", "avatar"])

    def test_playing_offers_subtitles(self):
        keys = [o["key"] for o in _opts("playing")]
        self.assertEqual(keys, ["player_movie", "player_tv", "subs_service", "auto_subs"])
        off = {o["key"]: o for o in _opts("playing", a4k=False)}
        on = {o["key"]: o for o in _opts("playing", a4k=True)}
        self.assertEqual((off["subs_service"]["value"], off["subs_service"]["state"]), ("Not set up", "warn"))
        self.assertEqual(on["subs_service"]["value"], "a4kSubtitles")

    def test_hub_never_reads_secrets(self):
        src = open(hub.__file__, encoding="utf-8").read()
        for word in ("_token", "getSetting(", "TraktUserToken", "access_token", "getSettingString("):
            self.assertNotIn(word, src)

    def test_settings_screen_xml_is_valid(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(os.path.join(HELPER, "resources", "skins", "Default", "1080i", "KozieSettings.xml")).getroot()
        ids = {c.get("id") for c in root.iter("control") if c.get("id")}
        self.assertTrue({"100", "200"} <= ids)


class A4kTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def fake_rpc(self, values):
        def rpc(method, params=None):
            if method == "Settings.GetSettingValue":
                return {"value": values.get(params["setting"], "")}
            if method == "Settings.SetSettingValue":
                values[params["setting"]] = params["value"]
                self.calls.append(params["setting"])
                return True
            return {}
        return rpc

    def test_not_installed_means_try_later(self):
        with mock.patch.object(subtitles, "a4k_installed", return_value=False):
            self.assertIsNone(subtitles.use_a4k_by_default())

    def test_fills_only_empty_services(self):
        values = {"subtitles.movie": "", "subtitles.tv": "service.subtitles.opensubtitles"}
        with mock.patch.object(subtitles, "a4k_installed", return_value=True), \
                mock.patch.object(subtitles.kodi, "jsonrpc", side_effect=self.fake_rpc(values)):
            self.assertTrue(subtitles.use_a4k_by_default())
        self.assertEqual(values["subtitles.movie"], subtitles.A4K)
        self.assertEqual(values["subtitles.tv"], "service.subtitles.opensubtitles")
        self.assertEqual(self.calls, ["subtitles.movie"])

    def test_install_goes_through_kodi(self):
        with mock.patch.object(subtitles, "a4k_installed", return_value=False), \
                mock.patch.object(subtitles.kodi, "builtin") as b, \
                mock.patch.object(subtitles.kodi, "run_and_wait", return_value=True) as w:
            self.assertTrue(subtitles.install_a4k())
        self.assertEqual([c.args[0] for c in b.call_args_list], ["UpdateAddonRepos"])
        # The install runs in the background: Kozie waits for it (or her "no") before going on.
        self.assertEqual(w.call_args.args[0], "InstallAddon(service.subtitles.a4ksubtitles)")
        self.assertTrue(callable(w.call_args.kwargs["done"]))


if __name__ == "__main__":
    unittest.main()
