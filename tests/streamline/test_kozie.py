# -*- coding: utf-8 -*-
"""Kozie 1.0 (Arctic Fuse 3 base) checks: skin metadata and preset, and the slim Kozie Helper."""
import json
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

kodistubs.install()

from resources.lib import cleanup, tmdbh, traktlists  # noqa: E402

# Add-ons Kodi's official Omega repository doesn't have, other than the ones the Kozie
# repository points at (jurialmunkey's Omega folder) and Kozie's own helper.
NOT_ALLOWED_DEPS = {"script.texturemaker", "resource.images.arctic.splash", "resource.font.inter.unicode"}


class SkinTests(unittest.TestCase):
    def setUp(self):
        self.addon = ET.parse(os.path.join(SKIN, "addon.xml")).getroot()

    def test_identity_and_omega(self):
        self.assertEqual(self.addon.get("id"), "skin.streamline")
        self.assertEqual(self.addon.get("name"), "Kozie")
        deps = {i.get("addon"): i.get("version") for i in self.addon.findall("requires/import")}
        self.assertEqual(deps["xbmc.gui"], "5.17.0")  # Kodi 21 Omega
        self.assertFalse(NOT_ALLOWED_DEPS & set(deps))
        self.assertIn("script.streamline.helper", deps)
        self.assertIn("context.themoviedb.helper", deps)  # long-press: Trakt watched, lists, ratings
        self.assertIn("CC BY-NC-SA", self.addon.find(".//license").text)

    def test_credit_kept(self):
        lic = open(os.path.join(SKIN, "LICENSE.txt"), encoding="utf-8").read()
        self.assertIn("Arctic Fuse 3 by jurialmunkey", lic)
        self.assertIn("by-nc-sa/4.0", lic)

    def test_never_shares_arctic_fuse_settings(self):
        """Kozie's widget files must not land in Arctic Fuse's folder (would clobber Jimmy's AF3)."""
        for folder in ("1080i", "shortcuts"):
            for dirpath, _, files in os.walk(os.path.join(SKIN, folder)):
                for f in files:
                    if f.endswith((".xml", ".json")):
                        text = open(os.path.join(dirpath, f), encoding="utf-8").read()
                        self.assertNotIn("skin.arctic.fuse.3", text, f)

    def test_no_removed_dependency_used_at_startup(self):
        fonts = open(os.path.join(SKIN, "1080i", "Font.xml"), encoding="utf-8").read()
        self.assertNotIn("resource.font.inter.unicode", fonts)

    def test_kozie_preset(self):
        folder = os.path.join(SKIN, "shortcuts", "presets", "kozie")
        home = json.load(open(os.path.join(folder, "skinvariables-shortcut-homewidgets.json")))
        labels = [w["label"] for w in home]
        self.assertLessEqual(len(home), 10)  # Kozie 1.2: at most 10 rows on Home
        self.assertEqual(labels[0], "Continue Watching")  # local progress, no Trakt needed
        self.assertEqual(labels[1], "Top 10 TV Shows Today")
        # other rows that need Trakt are added by Kozie Helper once Trakt is connected
        sync = [w for w in home if "info=sync_" in w["path"]]
        self.assertEqual(len(sync), 1)
        self.assertIn("info=sync_currentlywatching", sync[0]["path"])
        for want in ("Trending Now", "K-Dramas", "Top 10 Movies Today"):
            self.assertIn(want, labels)
        top10 = [w for w in home if w["label"].startswith("Top 10")]
        self.assertTrue(all(w.get("widget_style") == "Ranked" for w in top10))
        for w in home:
            self.assertTrue(w["path"].startswith("plugin://plugin.video.themoviedb.helper/?"), w)
            self.assertNotIn("Crackle", w["label"])
        hubs = json.load(open(os.path.join(folder, "skinvariables-shortcut-hubs.json")))
        on = sorted(h["window"] for h in hubs if not h.get("disabled"))
        self.assertEqual(on, ["1101", "1102", "1107"])  # Movies, TV, Live TV (no Add-ons hub)

    def test_side_menu_strip(self):
        start = open(os.path.join(SKIN, "shortcuts", "skinvariables-startup.json"), encoding="utf-8").read()
        self.assertIn("Skin.SetBool(HomeSwitcher.Vertical)", start)
        home = open(os.path.join(SKIN, "1080i", "Includes_Home.xml"), encoding="utf-8").read()
        rail = home[home.index('<include name="Home_Switcher_Vert">'):home.index('<include name="Home_Switcher_Right_Buttons">')]
        self.assertIn("special://skin/extras/kozie/mark.png", rail)
        self.assertIn("special://skin/extras/kozie/wordmark.png", rail)
        self.assertIn('colordiffuse="ff000000"', rail)  # solid black strip
        for f in ("mark.png", "wordmark.png"):
            self.assertTrue(os.path.isfile(os.path.join(SKIN, "extras", "kozie", f)))
        ET.fromstring(home)  # still valid XML

    def test_hero_buttons_are_kozie_pills(self):
        hubs = open(os.path.join(SKIN, "1080i", "Includes_Hubs.xml"), encoding="utf-8").read()
        block = hubs[hubs.index('<include name="Hub_Spotlight_Button_Circle">'):hubs.index('<include name="Hub_Spotlight_OnLeft">')]
        self.assertIn("special://skin/extras/kozie/pill.png", block)
        # the button must be a sibling of the picture (inside the picture group Kodi drops its navigation)
        group = block[block.index('<control type="group" id="$PARAM[groupid]">'):block.index('<control type="button" id="$PARAM[id]">')]
        self.assertEqual(group.count("<control type=\"group\""), 1)
        self.assertNotIn("<nested", group)
        self.assertTrue(os.path.isfile(os.path.join(SKIN, "extras", "kozie", "pill.png")))

    def test_no_submenus_and_kozie_startup(self):
        home = open(os.path.join(SKIN, "1080i", "Includes_Home.xml"), encoding="utf-8").read()
        vert = home[home.index('<include name="Home_Vert_Movement">'):home.index('<include name="Home_Movement">')]
        self.assertNotIn("ActivateWindow(1181)", vert)  # Left / Info in the side menu: no sub-menu
        hubs = open(os.path.join(SKIN, "1080i", "Includes_Hubs.xml"), encoding="utf-8").read()
        self.assertIn("Skin.HasSetting(HomeSwitcher.Vertical)\">SetFocus(400)</onclick>", hubs)
        objs = open(os.path.join(SKIN, "1080i", "Includes_Objects.xml"), encoding="utf-8").read()
        logo = objs[objs.index('<include name="Object_StartUp_Logo">'):objs.index('<include name="Object_StartUp_Weather">')]
        self.assertIn("extras/kozie/wordmark.png", logo)
        self.assertNotIn("Arctic", logo)

    def test_first_start_applies_preset_without_wizard(self):
        s = open(os.path.join(SKIN, "shortcuts", "skinvariables-startup.json"), encoding="utf-8").read()
        self.assertIn("preset=kozie", s)
        self.assertNotIn("Skin.SetBool(SetupWizard.Pending)", s)
        preset = json.load(open(os.path.join(SKIN, "shortcuts", "builtins", "skinvariables-setupwizard-preset.json")))
        self.assertIn("preset_kozie", preset["parts"])


class TmdbHelperDefaultsTests(unittest.TestCase):
    def setUp(self):
        kodistubs.Addon.STORE.pop(tmdbh.TMDB_HELPER, None)

    def test_fills_only_empty(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["sync_provider_watched"] = "trakt"  # Jimmy's own choice
        self.assertTrue(tmdbh.set_local_defaults())
        self.assertEqual(store["sync_provider_watched"], "trakt")
        self.assertEqual(store["sync_provider_collection"], "kodi")
        self.assertEqual(store["sync_provider_watchlist"], "never")
        self.assertFalse(tmdbh.set_local_defaults())

    def test_use_trakt_keeps_other_providers(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store.update({"sync_provider_watched": "kodi", "sync_provider_watchlist": "never",
                      "sync_provider_collection": "simkl", "sync_provider_scrobbling": ""})
        tmdbh.use_trakt()
        self.assertEqual(store["sync_provider_watched"], "trakt")
        self.assertEqual(store["sync_provider_watchlist"], "trakt")
        self.assertEqual(store["sync_provider_collection"], "simkl")
        self.assertEqual(store["sync_provider_scrobbling"], "trakt")


class DefaultPlayerTests(unittest.TestCase):
    """Jimmy's call (Dec 3): use TMDb Helper's default player when one is set."""

    def test_restore_turns_auto_select_back_on_and_keeps_players(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store.update({"default_player_provider": False, "default_player_movies": "x.json play_movie",
                      "default_player_episodes": ""})
        self.assertTrue(tmdbh.restore_default_player())
        self.assertTrue(store["default_player_provider"])
        self.assertEqual(store["default_player_movies"], "x.json play_movie")  # never touched
        self.assertEqual(store["default_player_episodes"], "")

    def test_no_code_path_clears_players_any_more(self):
        self.assertFalse(hasattr(tmdbh, "always_choose_source"))

    def test_has_default_player(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store.update({"default_player_movies": "x.json play_movie", "default_player_episodes": ""})
        self.assertTrue(tmdbh.has_default_player("movie"))
        self.assertFalse(tmdbh.has_default_player("tv"))
        self.assertFalse(tmdbh.has_default_player("bogus"))

    def test_choose_default_player_only_fixed_kinds(self):
        self.assertFalse(tmdbh.choose_default_player("movie)|Quit("))
        self.assertTrue(tmdbh.choose_default_player("tv"))


class TraktListsTests(unittest.TestCase):
    def test_safe_path(self):
        ok = "plugin://plugin.video.themoviedb.helper/?info=trakt_userlist&list_slug=k-dramas&user_slug=me"
        self.assertTrue(traktlists.safe_path(ok))
        for bad in ("plugin://plugin.video.evil/?x=1", ok + "&x=$INFO[System.Time]", ok + ")", "", "x" * 700):
            self.assertFalse(traktlists.safe_path(bad), bad)

    def test_apply_replaces_only_kozie_rows_after_first(self):
        rows = [{"label": "Continue Watching", "path": "p1", "guid": "guid-aaaa"},
                {"label": "Old list", "path": "plugin://plugin.video.themoviedb.helper/?info=x", "guid": "guid-kozie12345678"},
                {"label": "Trending Now", "path": "p2", "guid": "guid-bbbb"}]
        path = "plugin://plugin.video.themoviedb.helper/?info=sync_watchlist&tmdb_type=movie"
        cw = "plugin://plugin.video.themoviedb.helper/?info=sync_currentlywatching&tmdb_type=both"
        out = traktlists.apply(rows, [("Watchlist: movies", path, "Poster"), ("Keep watching", cw, "Landscape"),
                                      ("Bad", "plugin://evil/?x", "Poster")])
        self.assertEqual([r["label"] for r in out], ["Keep watching", "Continue Watching", "Watchlist: movies", "Trending Now"])
        new = out[2]
        self.assertTrue(new["guid"].startswith("guid-kozie"))
        self.assertTrue(new["path"].startswith(path + "&reload="))
        self.assertEqual(traktlists._base(new["path"]), path)

    def test_save_and_load_roundtrip(self):
        tmp = tempfile.mkdtemp()
        real = traktlists._home_path
        traktlists._home_path = lambda: os.path.join(tmp, "home.json")
        try:
            self.assertIsNone(traktlists.load_home())
            traktlists.save_home([{"label": "A"}])
            self.assertEqual(traktlists.load_home(), [{"label": "A"}])
        finally:
            traktlists._home_path = real


class PlayerFileCleanupTests(unittest.TestCase):
    """Old player files Kozie Helper wrote are removed only when unchanged; nothing else is touched."""

    def setUp(self):
        from pathlib import Path
        self.tmp = Path(tempfile.mkdtemp())
        self.folder = self.tmp / "players"
        self.folder.mkdir()
        self.ledger = self.tmp / "ledger.json"

    def tearDown(self):
        shutil.rmtree(str(self.tmp), ignore_errors=True)

    def test_removes_only_unchanged_kozie_files(self):
        listed = {"direct.a.json": b'{"a":1}', "direct.b.json": b'{"b":1}'}
        for name, data in listed.items():
            (self.folder / name).write_bytes(data)
        self.ledger.write_text(json.dumps({n: cleanup.digest(d) for n, d in listed.items()}))
        (self.folder / "direct.b.json").write_text('{"edited": true}')
        (self.folder / "mine.json").write_text("{}")
        (self.folder / "kozie.playback.json").write_text('{"edited": true}')
        removed = cleanup.tidy(self.folder, self.ledger)
        self.assertEqual(removed, ["direct.a.json"])
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         ["direct.b.json", "kozie.playback.json", "mine.json"])
        self.assertFalse(self.ledger.exists())
        self.assertEqual(cleanup.tidy(self.folder, self.ledger), [])  # nothing left to do

    def test_known_shipped_file_removed_when_unchanged(self):
        name, hashes = next(iter(cleanup.KNOWN.items()))
        real = cleanup.digest
        cleanup.digest = lambda data: next(iter(hashes)) if data == b"shipped" else real(data)
        try:
            (self.folder / name).write_bytes(b"shipped")
            self.assertEqual(cleanup.tidy(self.folder, self.ledger), [name])
        finally:
            cleanup.digest = real

    def test_refuses_symlinks_and_bad_ledgers(self):
        outside = self.tmp / "outside.json"
        outside.write_bytes(b"x")
        (self.folder / "direct.c.json").symlink_to(outside)
        self.ledger.write_text(json.dumps({"direct.c.json": cleanup.digest(b"x")}))
        cleanup.tidy(self.folder, self.ledger)
        self.assertTrue((self.folder / "direct.c.json").is_symlink())
        self.assertEqual(outside.read_bytes(), b"x")
        for bad in ('[]', '{"../evil.json": "%s"}' % ("0" * 64), '{"a.json": "nothex"}'):
            self.ledger.write_text(bad)
            with self.assertRaises(ValueError, msg=bad):
                cleanup.tidy(self.folder, self.ledger)

    def test_default_players_pointing_at_removed_files_are_cleared(self):
        kodistubs.Addon.STORE.pop(tmdbh.TMDB_HELPER, None)
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["default_player_movies"] = "direct.a.json play_movie"
        store["default_player_episodes"] = "mine.json play_episode"
        self.assertEqual(tmdbh.clear_default_players_using(["direct.a.json"]), 1)
        self.assertEqual(store["default_player_movies"], "")
        self.assertEqual(store["default_player_episodes"], "mine.json play_episode")


class NoBuiltInSourcesTests(unittest.TestCase):
    """1.8: Kozie ships no playback add-on, no player files for other add-ons, and no source hooks."""

    def test_nothing_left_in_the_package(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "addons", "plugin.video.kozie")))
        self.assertFalse(os.path.exists(os.path.join(HELPER, "resources", "playerpack")))
        for addon in ("script.streamline.helper", "skin.streamline", "repository.kozie"):
            for dirpath, _, files in os.walk(os.path.join(ROOT, "addons", addon)):
                for f in files:
                    if not f.endswith((".py", ".xml", ".po", ".json")) or f == "cleanup.py":
                        continue
                    text = open(os.path.join(dirpath, f), encoding="utf-8", errors="ignore").read().lower()
                    for word in ("plugin.video.kozie", "kozie playback", "premiumize", "real-debrid",
                                 "debrid", "scraper", "compatible players", "torrent"):
                        if word == "scraper" and f.startswith("script-cu-lrclyrics"):
                            continue  # the lyrics add-on's own word for its lyric sources
                        self.assertNotIn(word, text, (f, word))

    def test_builder_ships_only_kozie(self):
        text = open(os.path.join(ROOT, "tools", "streamline", "make_repo.py"), encoding="utf-8").read()
        self.assertIn('SHIP = ["repository.kozie", "script.streamline.helper", "skin.streamline"]', text)

    def test_repository_carries_a4k_feed(self):
        text = open(os.path.join(ROOT, "addons", "repository.kozie", "addon.xml"), encoding="utf-8").read()
        self.assertIn("https://raw.githubusercontent.com/newt-sc/a4kSubtitles/master/packages/addons.xml", text)
        self.assertNotIn("jellyfin", text.lower())


class HelperPackageTests(unittest.TestCase):
    def test_no_crackle_archive_or_secrets(self):
        for dirpath, _, files in os.walk(HELPER):
            for f in files:
                if f.endswith((".py", ".xml", ".po")):
                    text = open(os.path.join(dirpath, f), encoding="utf-8").read().lower()
                    self.assertNotIn("plugin.video.crackle", text, f)
                    self.assertNotIn("archive.org", text, f)
                    self.assertNotIn("access_token", text, f)

    def test_touch_keymap_parses(self):
        root = ET.parse(os.path.join(HELPER, "resources", "keymaps", "streamline_touch.xml")).getroot()
        self.assertEqual(root.tag, "keymap")
        for w in root:
            if w.tag.lower() == "home":  # only the hold-Back shortcut; sideways swipes still scroll rows
                self.assertIsNone(w.find("touch"))


if __name__ == "__main__":
    unittest.main()
