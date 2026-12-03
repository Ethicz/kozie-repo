# -*- coding: utf-8 -*-
"""Kozie 1.6: Kozie Settings screen (Kozie Helper) and Scrapers (Kozie Playback).

Checks: scraper On/Off logic, the published status never carries a key or token, the Settings
screen shows the right states from plain flags only, and bad published data is ignored."""
import importlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
PLAYBACK = os.path.join(ROOT, "addons", "plugin.video.kozie")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()
for _name in ("WindowXMLDialog", "ControlList"):
    if not hasattr(sys.modules["xbmcgui"], _name):
        setattr(sys.modules["xbmcgui"], _name, getattr(kodistubs, _name, object))

from resources.lib import hub, kodi, tmdbh, trakt  # noqa: E402  (Kozie Helper)

PKG = "kozie_playback_lib"
if PKG not in sys.modules:
    _lib = os.path.join(PLAYBACK, "resources", "lib")
    _spec = importlib.util.spec_from_file_location(PKG, os.path.join(_lib, "__init__.py"),
                                                   submodule_search_locations=[_lib])
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[PKG] = _mod
    _spec.loader.exec_module(_mod)
config = importlib.import_module(PKG + ".config")
scraper_admin = importlib.import_module(PKG + ".scraper_admin")
status = importlib.import_module(PKG + ".status")
manager = importlib.import_module(PKG + ".scraper_manager")
extensions = importlib.import_module(PKG + ".extensions")

SECRET = "pm-SECRET-key-123"


class PlaybackProfile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="kz-hub-")
        self.p = mock.patch.object(config, "profile", return_value=self.dir)
        self.p.start()
        self.store = dict(kodistubs.Addon.STORE.get("plugin.video.kozie", {}))
        kodistubs.Addon.STORE["plugin.video.kozie"] = {}
        kodistubs.Window.PROPS.clear()

    def tearDown(self):
        self.p.stop()
        kodistubs.Addon.STORE["plugin.video.kozie"] = self.store
        shutil.rmtree(self.dir, ignore_errors=True)


class ScraperTests(PlaybackProfile):
    def test_builtin_listed_on_by_default(self):
        rows = scraper_admin.rows(config.load(), installed=[])
        self.assertEqual(rows[0]["key"], "builtin:archive_org")
        self.assertEqual(rows[0]["name"], "Internet Archive")
        self.assertTrue(rows[0]["on"])
        self.assertEqual(scraper_admin.summary(rows), "1 of 1 on")

    def test_builtin_toggle_off_and_on(self):
        with mock.patch.object(extensions, "discover", return_value=[]):
            self.assertTrue(scraper_admin.toggle("builtin:archive_org"))
            cfg = config.load()
            self.assertIn("archive_org", cfg["builtin_off"])
            self.assertEqual(manager.discover(off=cfg["builtin_off"]), [])
            self.assertTrue(scraper_admin.toggle("builtin:archive_org"))
            self.assertNotIn("archive_org", config.load()["builtin_off"])

    def test_old_master_switch_off_is_respected_and_reversible(self):
        cfg = config.load(); cfg["archive"] = False; config.save(cfg)
        rows = scraper_admin.rows(config.load(), installed=[])
        self.assertFalse(rows[0]["on"])
        with mock.patch.object(extensions, "discover", return_value=[]):
            scraper_admin.toggle("builtin:archive_org")
        cfg = config.load()
        self.assertTrue(cfg["archive"])
        self.assertEqual(cfg["builtin_off"], [])

    def test_installed_addon_listed_off_until_approved(self):
        rows = scraper_admin.rows(config.load(), installed=[("plugin.video.pdmovies", {})])
        addon = [r for r in rows if r["key"] == "addon:plugin.video.pdmovies"][0]
        self.assertFalse(addon["on"])
        self.assertEqual(scraper_admin.summary(rows), "1 of 2 on")

    def test_turning_addon_off_revokes_approval(self):
        cfg = config.load(); cfg["extensions"] = [{"id": "plugin.video.pdmovies", "service": ""}]; config.save(cfg)
        with mock.patch.object(extensions, "discover", return_value=[("plugin.video.pdmovies", {})]), \
                mock.patch.object(extensions, "revoke") as revoke:
            self.assertTrue(scraper_admin.toggle("addon:plugin.video.pdmovies"))
        revoke.assert_called_once_with("provider", "plugin.video.pdmovies")
        self.assertEqual(config.load()["extensions"], [])

    def test_turning_addon_on_needs_the_approval_yes(self):
        with mock.patch.object(extensions, "discover", return_value=[("plugin.video.pdmovies", {})]), \
                mock.patch.object(extensions, "inspect", return_value=({"services": []}, b"", "", {})), \
                mock.patch.object(extensions, "ask", return_value=False), \
                mock.patch.object(extensions, "approve") as approve, \
                mock.patch("%s.setup.approve" % PKG, return_value=True):
            self.assertFalse(scraper_admin.toggle("addon:plugin.video.pdmovies"))
        approve.assert_not_called()
        self.assertEqual(config.load()["extensions"], [])

    def test_bad_keys_do_nothing(self):
        for key in ("", "builtin:", "addon:../../x", "shell:rm", "addon:a,b", None, 5):
            self.assertFalse(scraper_admin.toggle(key))

    def test_missing_addon_still_shown_so_it_can_be_switched_off(self):
        cfg = config.load(); cfg["extensions"] = [{"id": "plugin.video.gone", "service": ""}]
        rows = scraper_admin.rows(cfg, installed=[])
        gone = [r for r in rows if r["key"] == "addon:plugin.video.gone"][0]
        self.assertTrue(gone["on"])


class StatusTests(PlaybackProfile):
    def test_status_never_contains_key_or_token(self):
        config.set_token(SECRET)
        kodistubs.Addon.STORE["plugin.video.kozie"]["rd_token"] = "rd-SECRET-456"
        cfg = config.load(); cfg["premiumize"] = True; cfg["realdebrid"] = True; cfg["auto"] = True
        vals = status.values(cfg, scraper_rows=[])
        self.assertEqual(vals["Premiumize"], "1")
        self.assertEqual(vals["RealDebrid"], "1")
        self.assertEqual(vals["Auto"], "1")
        blob = json.dumps(vals)
        self.assertNotIn("SECRET", blob)

    def test_publish_writes_home_window_flags(self):
        with mock.patch.object(extensions, "discover", return_value=[]):
            cfg = config.load(); cfg["auto"] = True; config.save(cfg)
        home = kodistubs.Window(10000)
        self.assertEqual(home.getProperty("Kozie.Playback.Ready"), "1")
        self.assertEqual(home.getProperty("Kozie.Playback.Auto"), "1")
        self.assertEqual(home.getProperty("Kozie.Playback.Premiumize"), "")
        listed = json.loads(home.getProperty("Kozie.Playback.ScraperList"))
        self.assertEqual(listed[0]["key"], "builtin:archive_org")


class HubTests(unittest.TestCase):
    def flags(self, **kw):
        props = {"Window(Home).Property(Kozie.Playback.%s)" % k: v for k, v in kw.items()}
        return mock.patch.object(kodi, "info", side_effect=lambda label: props.get(label, ""))

    def test_accounts_show_states_from_flags(self):
        with self.flags(Ready="1", Premiumize="1", RealDebrid=""), \
                mock.patch.object(kodi, "playback_enabled", return_value=True), \
                mock.patch.object(trakt, "connected", return_value=False):
            opts = {o["key"]: o for o in hub.options("accounts")}
        self.assertEqual(opts["trakt"]["value"], "Not connected")
        self.assertEqual(opts["premiumize"]["value"], "Connected")
        self.assertEqual(opts["premiumize"]["state"], "on")
        self.assertEqual(opts["realdebrid"]["state"], "off")

    def test_without_playback_the_screen_explains(self):
        with mock.patch.object(kodi, "playback_enabled", return_value=False), \
                mock.patch.object(trakt, "connected", return_value=True):
            keys = [o["key"] for o in hub.options("accounts")]
            scr = hub.options("scrapers")
        self.assertIn("need_playback", keys)
        self.assertEqual([o["key"] for o in scr], ["need_playback"])

    def test_scrapers_section_lists_each_scraper(self):
        lst = json.dumps([{"key": "builtin:archive_org", "name": "Internet Archive", "about": "PD films", "on": True},
                          {"key": "addon:plugin.video.pd", "name": "PD Movies", "about": "Add-on", "on": False}])
        with self.flags(Ready="1", ScraperList=lst, Scrapers="1 of 2 on"), \
                mock.patch.object(kodi, "playback_enabled", return_value=True):
            opts = hub.options("scrapers")
        self.assertEqual([o["key"] for o in opts][:2], ["scraper:builtin:archive_org", "scraper:addon:plugin.video.pd"])
        self.assertEqual(opts[0]["value"], "On")
        self.assertEqual(opts[1]["value"], "Off")
        self.assertEqual(opts[2]["value"], "1 of 2 on")

    def test_bad_published_scraper_data_is_ignored(self):
        lst = json.dumps([{"key": "addon:x),Quit(", "name": "evil"}, {"key": 5}, "junk",
                          {"key": "builtin:ok", "name": "[COLOR red]Fine[/COLOR]", "on": "yes"}])
        with self.flags(ScraperList=lst):
            rows = hub.scraper_list()
        self.assertEqual([r["key"] for r in rows], ["builtin:ok"])
        self.assertFalse(rows[0]["on"], "only a real true counts as On")
        with self.flags(ScraperList="{not json"):
            self.assertEqual(hub.scraper_list(), [])

    def test_scraper_toggle_runs_playback_with_a_checked_key(self):
        calls = []
        def fake(cmd, wait=False):
            calls.append(cmd)
            kodistubs.Window(10000).setProperty(hub.READY, "1")  # Playback finished
        with mock.patch.object(kodi, "builtin", side_effect=fake), \
                mock.patch.object(kodi, "playback_enabled", return_value=True):
            hub.run("scraper:builtin:archive_org")
            hub.run("scraper:addon:x),Quit(")
        self.assertEqual(calls, ["RunScript(plugin.video.kozie,toggle_scraper,key=builtin:archive_org)"])

    def test_playback_waits_for_ready_and_clears_it_first(self):
        home = kodistubs.Window(10000)
        home.setProperty(hub.READY, "1")  # stale flag from earlier must not count
        with mock.patch.object(kodi, "builtin"), mock.patch.object(kodi, "playback_enabled", return_value=True):
            self.assertFalse(hub.playback("status", timeout=0.3))
        with mock.patch.object(kodi, "playback_enabled", return_value=False):
            self.assertFalse(hub.playback("status"))

    def test_every_section_has_options(self):
        with mock.patch.object(kodi, "playback_enabled", return_value=False), \
                mock.patch.object(trakt, "connected", return_value=False), \
                mock.patch.object(tmdbh, "has_default_player", return_value=False), \
                mock.patch("resources.lib.appearance.big_text_on", return_value=False), \
                mock.patch("resources.lib.appearance.high_contrast_on", return_value=False), \
                mock.patch("resources.lib.appearance.reduce_motion_on", return_value=False):
            for key, *_ in hub.SECTIONS:
                self.assertTrue(hub.options(key), key)

    def test_hub_never_reads_secrets(self):
        src = open(hub.__file__, encoding="utf-8").read()
        for word in ("premiumize_token", "rd_token", "getSetting(", "TraktUserToken", "access_token"):
            self.assertNotIn(word, src)

    def test_settings_screen_xml_is_valid(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(os.path.join(HELPER, "resources", "skins", "Default", "1080i", "KozieSettings.xml")).getroot()
        ids = {c.get("id") for c in root.iter("control") if c.get("id")}
        self.assertTrue({"100", "200"} <= ids)


if __name__ == "__main__":
    unittest.main()
