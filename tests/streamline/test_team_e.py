# -*- coding: utf-8 -*-
"""Team E (Kozie 1.2): Kozie Helper setup, subtitles, look toggles, row copy and re-apply, search hint,
plain-language text. Uses kodistubs without changing it: the few extra Kodi APIs needed here
(getSettingInt/setSettingInt, xbmcvfs.File, JSON-RPC settings) are patched in per test."""
import json
import os
import re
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

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import appearance, kodi, rowcopy, text, tmdbh, traktlists  # noqa: E402

TMDBH = traktlists.TMDBH
USERLIST = TMDBH + "?info=trakt_userlist&list_name=K%20Dramas&list_slug=k-dramas&user_slug=jimmy"
MYLIST = TMDBH + "?info=sync_watchlist&tmdb_type=both"


def _int_api():
    """Kodi's Addon.getSettingInt/setSettingInt on the stub, added only for these tests."""
    cls = kodistubs.Addon
    if not hasattr(cls, "getSettingInt"):
        cls.getSettingInt = lambda self, k: int(self.settings.get(k, 0) or 0)
        cls.setSettingInt = lambda self, k, v: self.settings.__setitem__(k, int(v))


class FakeRPC:
    """Kodi settings behind JSON-RPC Settings.Get/SetSettingValue."""

    def __init__(self, values, options=None):
        self.values = dict(values)
        self.options = options or {}
        self.sets = []
        self.real = kodi.xbmc.executeJSONRPC

    def __call__(self, raw):
        req = json.loads(raw)
        method, params = req["method"], req.get("params", {})
        if method == "Settings.GetSettingValue":
            if params["setting"] not in self.values:
                return json.dumps({"error": {"message": "Invalid params."}})
            return json.dumps({"result": {"value": self.values[params["setting"]]}})
        if method == "Settings.SetSettingValue":
            self.sets.append((params["setting"], params["value"]))
            self.values[params["setting"]] = params["value"]
            return json.dumps({"result": True})
        if method == "Settings.GetSettings":
            settings = [{"id": k, "options": [{"value": v} for v in opts]} for k, opts in self.options.items()]
            return json.dumps({"result": {"settings": settings}})
        return json.dumps({"result": {}})

    def __enter__(self):
        kodi.xbmc.executeJSONRPC = self
        return self

    def __exit__(self, *a):
        kodi.xbmc.executeJSONRPC = self.real


KODI_DEFAULTS = {s: d for s, d, _ in appearance.SUBTITLES}
KODI_DEFAULTS.update({"subtitles.fontname": "DEFAULT", "lookandfeel.font": "Default",
                      "lookandfeel.skincolors": "SKINDEFAULT"})


class SubtitleStyleTests(unittest.TestCase):
    def test_modern_style_no_box_on_defaults(self):
        with FakeRPC(KODI_DEFAULTS) as rpc:
            changed = appearance.apply_subtitle_style()
        v = rpc.values
        self.assertEqual(v["subtitles.backgroundtype"], 1)  # soft shadow
        self.assertNotIn(v["subtitles.backgroundtype"], (2, 3))  # never a box
        self.assertEqual(v["subtitles.fontsize"], 30)  # 2.0.1: "Medium" (44 was too big)
        self.assertLessEqual(v["subtitles.fontsize"], 52)
        self.assertEqual(v["subtitles.fontsize"] % 2, 0)    # Kodi's step is 2
        self.assertIn(v["subtitles.style"], (1, 3))          # bold
        self.assertEqual(v["subtitles.colorpick"], "FFFFFFFF")
        self.assertEqual(v["subtitles.bordersize"], 0)      # plain: no outline (Jimmy, 4 Dec 2026)
        self.assertEqual(v["subtitles.blur"], 0)
        self.assertEqual(set(changed), {"subtitles.fontsize", "subtitles.style", "subtitles.bordersize",
                                        "subtitles.backgroundtype", "subtitles.shadowopacity"})
        self.assertTrue(all(s.startswith("subtitles.") for s, _ in rpc.sets))

    def test_only_settings_still_at_default(self):
        mine = dict(KODI_DEFAULTS, **{"subtitles.fontsize": 60, "subtitles.backgroundtype": 2,
                                      "subtitles.style": 2})
        with FakeRPC(mine) as rpc:
            appearance.apply_subtitle_style()
        self.assertEqual(rpc.values["subtitles.fontsize"], 60)
        self.assertEqual(rpc.values["subtitles.backgroundtype"], 2)  # Jimmy's own choice stays
        self.assertEqual(rpc.values["subtitles.style"], 2)
        self.assertNotIn("subtitles.fontsize", [s for s, _ in rpc.sets])

    def test_kodi_unreachable_retries_later(self):
        with FakeRPC({}):
            self.assertIsNone(appearance.apply_subtitle_style())

    def test_values_valid_for_kodi_21(self):
        """Every id exists in Kodi 21's settings.xml and the value fits its type and range."""
        path = os.path.join(ROOT, "system", "settings", "settings.xml")
        if not os.path.exists(path):
            self.skipTest("no Kodi settings.xml")
        root = ET.parse(path).getroot()
        found = {s.get("id"): s for s in root.iter("setting")}
        for sid, default, value in appearance.SUBTITLES:
            self.assertIn(sid, found, sid)
            node = found[sid]
            self.assertEqual(str(default), node.findtext("default"), sid)
            if node.get("type") == "integer":
                self.assertIsInstance(value, int, sid)
                lo, hi = node.findtext("constraints/minimum"), node.findtext("constraints/maximum")
                opts = [o.text for o in node.iter("option")]
                if opts:
                    self.assertIn(str(value), opts, sid)
                if lo and hi:
                    self.assertTrue(int(lo) <= value <= int(hi), sid)


class SubtitleFontTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.fonts = os.path.join(self.tmp, "home", "media", "Fonts")
        self.real_tp = appearance.xbmcvfs.translatePath
        self.real_dir = appearance._skin_fonts_dir
        appearance._skin_fonts_dir = lambda: os.path.join(SKIN, "fonts")
        appearance.xbmcvfs.translatePath = lambda p: self.fonts if p == appearance.USER_FONTS else self.real_tp(p)

    def tearDown(self):
        appearance.xbmcvfs.translatePath = self.real_tp
        appearance._skin_fonts_dir = self.real_dir
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_inter_copied_then_selected_once_listed(self):
        with FakeRPC(KODI_DEFAULTS) as rpc:
            self.assertFalse(appearance.apply_subtitle_font())   # Kodi lists new fonts after a restart
            self.assertEqual(sorted(os.listdir(self.fonts)), sorted(appearance.FONT_FILES))
            self.assertEqual(rpc.values["subtitles.fontname"], "DEFAULT")
        with FakeRPC(KODI_DEFAULTS, {"subtitles.fontname": ["DEFAULT", "Inter Display"]}) as rpc:
            self.assertTrue(appearance.apply_subtitle_font())
            self.assertEqual(rpc.values["subtitles.fontname"], "Inter Display")

    def test_own_font_left_alone(self):
        with FakeRPC(dict(KODI_DEFAULTS, **{"subtitles.fontname": "Comic"})) as rpc:
            self.assertTrue(appearance.apply_subtitle_font())
        self.assertEqual(rpc.sets, [])
        self.assertFalse(os.path.exists(self.fonts))


class ThreadLimitTests(unittest.TestCase):
    def setUp(self):
        _int_api()
        kodistubs.Addon.STORE.pop(tmdbh.TMDB_HELPER, None)

    def test_unlimited_becomes_ten(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        self.assertTrue(tmdbh.set_thread_limit())
        self.assertEqual(store["max_threads"], 10)

    def test_own_value_kept(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["max_threads"] = 30
        self.assertTrue(tmdbh.set_thread_limit())
        self.assertEqual(store["max_threads"], 30)

    def test_allowlist(self):
        a = kodistubs.Addon(tmdbh.TMDB_HELPER)
        for bad in ("trakt_token", "tmdb_apikey", "fanarttv_clientkey", "max_threads2", "sync_provider_x"):
            with self.assertRaises(ValueError):
                tmdbh._set(a, "String", bad, "x")
        for ok in ("max_threads", "sync_provider_watched", "default_player_movies"):
            self.assertTrue(tmdbh.ALLOWED.match(ok))

    def test_only_allowed_tmdbh_keys_written_anywhere(self):
        """Static check: every TMDb Helper setting name the helper code writes is allowlisted."""
        for dirpath, _, files in os.walk(os.path.join(HELPER, "resources", "lib")):
            for f in files:
                if f.endswith(".py"):
                    src = open(os.path.join(dirpath, f), encoding="utf-8").read()
                    for key in re.findall(r'_set\(a, "\w+", "([^"]+)"', src):
                        self.assertTrue(tmdbh.ALLOWED.match(key), (f, key))
        tm = open(os.path.join(HELPER, "resources", "lib", "tmdbh.py"), encoding="utf-8").read()
        self.assertEqual(re.findall(r"\ba\.setSetting", tm), [])  # TMDb Helper writes only through _set()


class LookToggleTests(unittest.TestCase):
    def setUp(self):
        self.real = (appearance.large_available, appearance.contrast_available)

    def tearDown(self):
        appearance.large_available, appearance.contrast_available = self.real

    def test_big_text_and_contrast_switch_kodi_settings(self):
        appearance.large_available = lambda: True
        appearance.contrast_available = lambda: True
        with FakeRPC(KODI_DEFAULTS) as rpc:
            self.assertTrue(appearance.set_big_text(True))
            self.assertTrue(appearance.set_high_contrast(True))
            self.assertEqual(rpc.values["lookandfeel.font"], "Large")
            self.assertEqual(rpc.values["lookandfeel.skincolors"], "high contrast")
            self.assertTrue(appearance.big_text_on() and appearance.high_contrast_on())
            self.assertTrue(appearance.set_big_text(False))
            self.assertTrue(appearance.set_high_contrast(False))
            self.assertEqual(rpc.values["lookandfeel.font"], "Default")
            self.assertEqual(rpc.values["lookandfeel.skincolors"], "SKINDEFAULT")

    def test_missing_fontset_refused_and_other_choices_kept(self):
        appearance.large_available = lambda: False
        appearance.contrast_available = lambda: False
        with FakeRPC(dict(KODI_DEFAULTS, **{"lookandfeel.skincolors": "Midnight"})) as rpc:
            self.assertFalse(appearance.set_big_text(True))
            self.assertFalse(appearance.set_high_contrast(True))
            self.assertTrue(appearance.set_high_contrast(False))   # not ours: left alone
        self.assertEqual(rpc.sets, [])

    def test_skin_names_match_kodi(self):
        """When Team C's files exist, the ids Kozie switches to must be in them."""
        font = os.path.join(SKIN, "1080i", "Font.xml")
        ids = [f.get("id") for f in ET.parse(font).getroot().iter("fontset")]
        self.assertIn(appearance.FONT_NORMAL, ids)
        if appearance.FONT_LARGE not in ids:
            self.skipTest("Large fontset not added yet (Team C)")


class ReduceMotionTests(unittest.TestCase):
    def setUp(self):
        kodistubs.SKIN.pop("Kozie.ReduceMotion", None)
        kodistubs.Addon("script.streamline.helper").settings.pop("reduce_motion", None)

    def test_skin_bool_follows_toggle_and_menu(self):
        if not hasattr(kodi.xbmc, "Player"):  # service.py subclasses xbmc.Player; not in kodistubs
            kodi.xbmc.Player = type("Player", (), {"__init__": lambda self, *a: None})
        from resources.lib import menu, service
        helper = kodistubs.Addon("script.streamline.helper")
        self.assertFalse(appearance.reduce_motion_on())
        helper.setSettingBool("reduce_motion", True)       # settings toggle changed
        with FakeRPC(KODI_DEFAULTS):
            service.look_to_kodi()
        self.assertTrue(appearance.reduce_motion_on())
        self.assertIn("Skin.SetBool(Kozie.ReduceMotion)", kodistubs.BUILTINS)
        with FakeRPC(KODI_DEFAULTS):
            self.assertTrue(menu.reduce_motion())           # menu toggles it back off
        self.assertFalse(appearance.reduce_motion_on())
        self.assertIn("Skin.Reset(Kozie.ReduceMotion)", kodistubs.BUILTINS)
        self.assertFalse(helper.getSettingBool("reduce_motion"))
        kodistubs.SKIN["Kozie.ReduceMotion"] = True         # set elsewhere: shown at start
        with FakeRPC(KODI_DEFAULTS):
            service.look_from_kodi()
        self.assertTrue(helper.getSettingBool("reduce_motion"))

    def test_setting_and_words(self):
        settings = open(os.path.join(HELPER, "resources", "settings.xml"), encoding="utf-8").read()
        self.assertIn('id="reduce_motion"', settings)
        # The switch itself is in Kozie Settings > Look (2.0.3: the helper's own page only opens it).
        self.assertEqual(text.STRINGS["hub_50"][1], "Stops sliding and drifting backgrounds.")


class RowCopyTests(unittest.TestCase):
    def test_round_trip(self):
        chosen = [("My List", MYLIST, "Poster"), ("K Dramas", USERLIST, "Landscape")]
        self.assertEqual(rowcopy.parse(rowcopy.dump(chosen)), chosen)
        data = json.loads(rowcopy.dump(chosen))
        self.assertEqual(set(data), {"kozie", "version", "preset", "rows"})

    def test_strict_checks(self):
        good = json.loads(rowcopy.dump([("My List", MYLIST, "Poster")]))
        bad = []
        bad.append(dict(good, token="abc"))                                    # unknown key
        bad.append(dict(good, version=2))
        bad.append(dict(good, version=True))
        bad.append(dict(good, preset="arctic"))
        bad.append(dict(good, kozie="settings"))
        bad.append(dict(good, rows="x"))
        bad.append(dict(good, rows=[{"label": "x", "path": MYLIST}] * 41))
        for row in ({"label": "x", "path": "plugin://plugin.video.evil/?info=x"},
                    {"label": "x", "path": TMDBH + "?info=trakt_userlist&x=$INFO[System.Time]"},
                    {"label": "x", "path": TMDBH + "?info=dir_settings"},
                    {"label": "x", "path": TMDBH + "?info=trakt_userlist&list_slug=a&reload=1"},
                    {"label": "x", "path": TMDBH + "?info=trakt_userlist&list_slug=a&list_slug=b"},
                    {"label": "x", "path": MYLIST, "style": "Huge"},
                    {"label": "x", "path": MYLIST, "access_token": "t"},
                    {"label": "", "path": MYLIST},
                    {"label": 5, "path": MYLIST},
                    {"path": MYLIST}):
            bad.append(dict(good, rows=[row]))
        for data in bad:
            with self.assertRaises(rowcopy.BadFile, msg=data):
                rowcopy.check(data)
        for text_ in ("", "not json", "[]", "x" * (rowcopy.MAX_BYTES + 1), b"\xff\xfe"):
            with self.assertRaises(rowcopy.BadFile):
                rowcopy.parse(text_)

    def test_labels_cleaned(self):
        data = {"kozie": "rows", "version": 1, "rows": [
            {"label": "[B]Fun[/B] <list> $INFO[System.Time] \x07", "path": MYLIST}]}
        self.assertEqual(rowcopy.check(data), [("Fun list", MYLIST, "Poster")])

    def test_from_home_takes_only_kozie_rows(self):
        rows = [{"label": "Trending", "path": TMDBH + "?info=trending_day", "guid": "guid-aaaa"},
                {"label": "K Dramas", "path": USERLIST + traktlists.RELOAD, "widget_style": "Landscape",
                 "guid": traktlists._guid(USERLIST)},
                {"label": "Odd", "path": "plugin://x/?y", "guid": "guid-kozie00000000"}]
        self.assertEqual(rowcopy.from_home(rows), [("K Dramas", USERLIST, "Landscape")])


class ReapplyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.real = (traktlists._home_path, rowcopy._saved_path, traktlists.rebuild)
        traktlists._home_path = lambda: os.path.join(self.tmp, "home.json")
        rowcopy._saved_path = lambda: os.path.join(self.tmp, "saved", rowcopy.FILE_NAME)
        self.rebuilt = []
        traktlists.rebuild = lambda: self.rebuilt.append(1)

    def tearDown(self):
        traktlists._home_path, rowcopy._saved_path, traktlists.rebuild = self.real
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_preset_reapply_restores_her_rows(self):
        preset = [{"label": "Trending Now", "path": "p1", "guid": "guid-a"},
                  {"label": "Top 10", "path": "p2", "guid": "guid-b"}]
        mine = traktlists.apply(preset, [("K Dramas", USERLIST, "Poster"), ("My List", MYLIST, "Poster")])
        traktlists.save_home(mine)
        self.assertTrue(rowcopy.remember_once())       # 1.1 install: remembered on first 1.2 start
        self.assertFalse(rowcopy.remember_once())      # only once
        traktlists.save_home(preset)                   # the skin puts its new preset back
        self.assertTrue(rowcopy.reapply())
        self.assertEqual(traktlists.load_home(), mine)
        self.assertEqual(self.rebuilt, [1])
        self.assertFalse(rowcopy.reapply())            # nothing to do the second time
        self.assertEqual(self.rebuilt, [1])

    def test_falls_back_to_skin_backup_of_11_rows(self):
        preset = [{"label": "Trending Now", "path": "p1", "guid": "guid-a"}]
        old = traktlists.apply(preset, [("K Dramas", USERLIST, "Poster")])
        backup = os.path.join(self.tmp, "kozie11", "home.json")
        os.makedirs(os.path.dirname(backup))
        with open(backup, "w") as f:
            json.dump(old, f)
        real_tp = rowcopy.xbmcvfs.translatePath
        rowcopy.xbmcvfs.translatePath = lambda p: backup if p == rowcopy.BACKUP else real_tp(p)
        try:
            traktlists.save_home(preset)
            self.assertTrue(rowcopy.reapply())
        finally:
            rowcopy.xbmcvfs.translatePath = real_tp
        self.assertEqual(rowcopy.from_home(traktlists.load_home()), [("K Dramas", USERLIST, "Poster")])
        self.assertEqual(rowcopy.remembered(), [("K Dramas", USERLIST, "Poster")])

    def test_nothing_remembered_does_nothing(self):
        traktlists.save_home([{"label": "A", "path": "p", "guid": "guid-a"}])
        self.assertFalse(rowcopy.reapply())
        self.assertEqual(self.rebuilt, [])

    def test_tampered_memory_ignored(self):
        os.makedirs(os.path.dirname(rowcopy._saved_path()))
        with open(rowcopy._saved_path(), "w") as f:
            f.write('{"kozie": "rows", "version": 1, "rows": [{"label": "x", "path": "plugin://evil/?a"}]}')
        traktlists.save_home([{"label": "A", "path": "p", "guid": "guid-a"}])
        self.assertFalse(rowcopy.reapply())

    def test_export_and_import_files(self):
        class File:
            def __init__(self, path, mode="r"):
                self.path, self.mode = path, mode

            def write(self, data):
                with open(self.path, "wb") as f:
                    f.write(data)
                return True

            def readBytes(self, n):
                with open(self.path, "rb") as f:
                    return bytearray(f.read(n))

            def close(self):
                pass

        real = getattr(rowcopy.xbmcvfs, "File", None)
        rowcopy.xbmcvfs.File = File
        try:
            preset = [{"label": "Trending Now", "path": "p1", "guid": "guid-a"}]
            traktlists.save_home(traktlists.apply(preset, [("K Dramas", USERLIST, "Poster")]))
            out = rowcopy.export_to(self.tmp)
            self.assertTrue(out.endswith("/" + rowcopy.FILE_NAME))
            saved = open(out, encoding="utf-8").read()
            self.assertNotIn("token", saved.lower())
            traktlists.save_home(preset)                # the other device
            self.assertTrue(rowcopy.import_from(out))
            self.assertEqual(rowcopy.from_home(traktlists.load_home()), [("K Dramas", USERLIST, "Poster")])
            with open(out, "w") as f:
                f.write('{"kozie": "rows", "version": 1, "rows": [], "password": "x"}')
            with self.assertRaises(rowcopy.BadFile):
                rowcopy.import_from(out)
        finally:
            if real is None:
                del rowcopy.xbmcvfs.File
            else:
                rowcopy.xbmcvfs.File = real


class ActionTests(unittest.TestCase):
    def test_reapply_short_form_and_unknown_ignored(self):
        import default
        calls = []
        real = rowcopy.reapply
        rowcopy.reapply = lambda: calls.append(1) or True
        try:
            self.assertTrue(default.main(["traktlists_reapply"]))
            self.assertTrue(default.main(["action=traktlists_reapply"]))
            self.assertIsNone(default.main(["action=__import__('os')"]))
            self.assertIsNone(default.main(["shell"]))
        finally:
            rowcopy.reapply = real
        self.assertEqual(calls, [1, 1])


class PlainWordsTests(unittest.TestCase):
    BANNED = re.compile(r"\b(widgets?|providers?|plugins?|sync|syncing|addon_data|json-rpc|api)\b", re.I)

    def test_helper_text_is_plain(self):
        for key, (sid, words) in text.STRINGS.items():
            self.assertIsNone(self.BANNED.search(words), (key, words))
            self.assertNotIn("—", words)  # no em dashes

    def test_po_matches_table_and_settings_labels_exist(self):
        po = open(os.path.join(HELPER, "resources", "language", "resource.language.en_gb", "strings.po"),
                  encoding="utf-8").read()
        ids = {int(i) for i in re.findall(r'msgctxt "#(\d+)"', po)}
        self.assertEqual(ids, {sid for sid, _ in text.STRINGS.values()})
        settings = open(os.path.join(HELPER, "resources", "settings.xml"), encoding="utf-8").read()
        for label in re.findall(r'label="(\d+)"', settings):
            self.assertIn(int(label), ids, label)
        for key in ("big_text", "high_contrast", "reduce_motion", "threads_done", "subs_style_done", "subs_font_done"):
            self.assertIn('id="%s"' % key, settings)

    def test_trakt_intro_before_code(self):
        words = text.STRINGS["trakt_intro"][1]
        self.assertIn("On your phone, go to the website and type the code.", words)


class SkinTeamEFilesTests(unittest.TestCase):
    FILES = ("DialogKeyboard.xml", "Dialog_DialogKeyboard.xml", "Custom_1105_Search.xml", "Includes_Search.xml",
             "LoginScreen.xml", "Custom_1195_SkinUserLoginScreen.xml", "Custom_1130_Dialog_SetupWizard.xml")


    def test_login_keeps_kodi_list_id(self):
        root = ET.parse(os.path.join(SKIN, "1080i", "LoginScreen.xml")).getroot()
        self.assertTrue(any(c.get("id") == "52" for c in root.iter("control")))
        self.assertIn("Who's watching?", open(os.path.join(SKIN, "1080i", "LoginScreen.xml"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()


class LabelBypassTests(unittest.TestCase):
    """QA review: removing one code must not rebuild another (Trakt names and imported files)."""

    def test_split_codes_cannot_rebuild(self):
        from resources.lib import traktlists as tl
        from resources.lib import rowcopy as rc
        for bad in ("$[B]INFO[ Network.IPAddress]", "$[[B]B]INFO[ System.FriendlyName]",
                    "$[[B]B]LOCALIZE[123]", "[[B]B]x[[/B]/B]", "a<b>c{d}$e"):
            for clean in (tl._clean_label, rc.clean_label):
                out = clean(bad)
                for ch in "$[]<>{}":
                    self.assertNotIn(ch, out, (bad, out))

    def test_ordinary_names_survive(self):
        from resources.lib import traktlists as tl
        self.assertEqual(tl._clean_label("[B]Mom's[/B] Picks & Faves"), "Mom's Picks & Faves")

    def test_paths_with_trailing_newline_refused(self):
        from resources.lib import traktlists as tl
        good = "plugin://plugin.video.themoviedb.helper/?info=trakt_userlist&list_slug=x"
        self.assertTrue(tl.safe_path(good))
        self.assertFalse(tl.safe_path(good + "\n"))


class RowEditorTests(unittest.TestCase):
    """Dec 3: Jimmy can add his own Trakt lists, genres and more to Home, Movies and TV Shows."""

    def setUp(self):
        from resources.lib import rows, traktlists
        self.rows, self.tl = rows, traktlists

    def test_make_row_is_safe(self):
        r = self.rows.make_row("Us [B]two[/B]", "info=trakt_userlist&list_slug=movies-with-us&user_slug=jimmy", "Poster")
        self.assertEqual(r["label"], "Us two")
        self.assertTrue(r["path"].endswith(self.tl.RELOAD))
        self.assertTrue(r["guid"].startswith("guid-kzrow"))
        self.assertFalse(r["guid"].startswith(self.tl.GUID))  # the Trakt picker never removes editor rows
        self.assertIsNone(self.rows.make_row("x", "info=popular)&tmdb_type=movie", "Poster"))
        self.assertIsNone(self.rows.make_row("x", "plugin://plugin.video.evil/?a=1", "Poster"))
        self.assertIsNone(self.rows.make_row("x", "info=popular&tmdb_type=movie", "Bogus"))
        self.assertIsNone(self.rows.make_row("$INFO[x]", "info=popular&tmdb_type=movie", "Poster"))

    def test_add_move_rename_restyle(self):
        rows = [{"label": "A", "path": self.tl.TMDBH + "?info=popular&tmdb_type=tv" + self.tl.RELOAD}]
        new = self.rows.make_row("Movies with us", "info=trakt_userlist&list_slug=us&user_slug=j", "Poster")
        self.assertTrue(self.rows.add(rows, new, at_top=True))
        self.assertFalse(self.rows.add(rows, new, at_top=False))  # no duplicates
        self.assertEqual(rows[0]["label"], "Movies with us")
        self.assertEqual(self.rows.move(rows, 0, 1), 1)
        self.assertEqual(rows[1]["label"], "Movies with us")
        self.assertEqual(self.rows.move(rows, 1, 1), 1)  # can't go past the end
        self.assertTrue(self.rows.rename(rows, 1, "Date night"))
        self.assertFalse(self.rows.rename(rows, 1, "[B][/B]"))
        self.assertTrue(self.rows.restyle(rows, 1, "Ranked"))
        self.assertFalse(self.rows.restyle(rows, 1, "Huge"))

    def test_genre_rows_and_tiles(self):
        name, q, style = self.rows.genre_row("movie", "Comedy", 35)
        self.assertIsNotNone(self.rows.make_row(name, q, style))
        for kind in ("movie", "tv"):
            self.assertIsNotNone(self.rows.make_row(*self.rows.GENRE_TILES[kind]))
        for label, q, style in self.rows.POPULAR:
            self.assertIsNotNone(self.rows.make_row(label, q, style), label)

    def test_in_cinemas_becomes_genre_tiles(self):
        R = self.tl.RELOAD
        rows = [{"label": "In Cinemas", "path": self.tl.TMDBH + "?info=now_playing&tmdb_type=movie" + R},
                {"label": "Coming Soon", "path": self.tl.TMDBH + "?info=upcoming&tmdb_type=movie" + R},
                {"label": "Popular", "path": self.tl.TMDBH + "?info=popular&tmdb_type=movie" + R}]
        self.assertTrue(self.rows.swap_in_genre_tiles(rows))
        self.assertEqual([r["label"] for r in rows], ["Movie Genres", "Popular"])
        self.assertFalse(self.rows.swap_in_genre_tiles(rows))


class ParentItemTests(unittest.TestCase):
    def test_turns_off_only_when_on(self):
        from resources.lib import appearance
        calls = []
        orig_get, orig_put = appearance.get, appearance.put
        try:
            appearance.get = lambda s: True
            appearance.put = lambda s, v: calls.append((s, v)) or True
            self.assertTrue(appearance.hide_parent_folder_item())
            self.assertEqual(calls, [("filelists.showparentdiritems", False)])
            calls.clear()
            appearance.get = lambda s: False
            self.assertTrue(appearance.hide_parent_folder_item())
            self.assertEqual(calls, [])
            appearance.get = lambda s: None
            self.assertFalse(appearance.hide_parent_folder_item())
        finally:
            appearance.get, appearance.put = orig_get, orig_put


class FileThumbsTests(unittest.TestCase):
    """2.8: Files shows stills from the drive: thumbnail and video information extraction on."""

    def test_turns_on_only_what_is_off(self):
        from resources.lib import appearance
        calls = []
        orig_get, orig_put = appearance.get, appearance.put
        try:
            values = {"myvideos.extractthumb": False, "myvideos.extractflags": True}
            appearance.get = values.get
            appearance.put = lambda s, v: calls.append((s, v)) or True
            self.assertTrue(appearance.video_file_thumbs())
            self.assertEqual(calls, [("myvideos.extractthumb", True)])
            calls.clear()
            appearance.get = lambda s: True
            self.assertTrue(appearance.video_file_thumbs())
            self.assertEqual(calls, [])
            appearance.get = lambda s: None
            self.assertFalse(appearance.video_file_thumbs())
        finally:
            appearance.get, appearance.put = orig_get, orig_put


class GenreArtOffTests(unittest.TestCase):
    """1.3.1: Kozie draws genre tiles itself; TMDb Helper's genre fanart lookups stay off."""

    def test_turns_genre_fanart_off_never_on(self):
        from resources.lib import tmdbh
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["genre_fanart"] = True
        self.assertTrue(tmdbh.genre_pictures_off())
        self.assertFalse(store["genre_fanart"])
        self.assertTrue(tmdbh.genre_pictures_off())
        self.assertFalse(store["genre_fanart"])
        self.assertFalse(hasattr(tmdbh, "genre_pictures_on"))


class ArtworkQualityTests(unittest.TestCase):
    """Kozie 1.7: TMDb Helper pictures sized for a 1080p TV (Highest -> Medium), never over a user choice."""

    def setUp(self):
        _int_api()
        kodistubs.Addon.STORE.pop(tmdbh.TMDB_HELPER, None)

    def test_highest_becomes_medium(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["artwork_quality"] = 0
        self.assertTrue(tmdbh.artwork_medium())
        self.assertEqual(store["artwork_quality"], 2)

    def test_unset_becomes_medium(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        self.assertTrue(tmdbh.artwork_medium())
        self.assertEqual(store["artwork_quality"], 2)

    def test_own_choice_kept(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        for own in (1, 3, 4):
            store["artwork_quality"] = own
            tmdbh.artwork_medium()
            self.assertEqual(store["artwork_quality"], own)

    def test_allowlisted_and_run_once(self):
        self.assertTrue(tmdbh.ALLOWED.fullmatch("artwork_quality"))
        self.assertFalse(tmdbh.ALLOWED.fullmatch("artwork_quality_fanart"))
        service = open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8").read()
        self.assertIn('getSettingBool("artwork_medium_done")', service)
        settings = open(os.path.join(HELPER, "resources", "settings.xml"), encoding="utf-8").read()
        self.assertIn('<setting id="artwork_medium_done" type="boolean"', settings)


class FewerLookupsTests(unittest.TestCase):
    """Kozie 1.7: posters Low and no online ratings lookups, each only if still at TMDb Helper's default."""

    def setUp(self):
        _int_api()
        kodistubs.Addon.STORE.pop(tmdbh.TMDB_HELPER, None)

    def test_defaults_become_lighter(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["artwork_quality_poster"] = -1
        store["use_online_ratings"] = True
        self.assertTrue(tmdbh.fewer_lookups())
        self.assertEqual(store["artwork_quality_poster"], 3)
        self.assertFalse(store["use_online_ratings"])

    def test_own_choices_kept(self):
        store = kodistubs.Addon(tmdbh.TMDB_HELPER).settings
        store["artwork_quality_poster"] = 1
        store["use_online_ratings"] = False
        tmdbh.fewer_lookups()
        self.assertEqual(store["artwork_quality_poster"], 1)
        self.assertFalse(store["use_online_ratings"])

    def test_allowlisted_and_run_once(self):
        for key in ("artwork_quality_poster", "use_online_ratings"):
            self.assertTrue(tmdbh.ALLOWED.fullmatch(key))
        service = open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8").read()
        self.assertIn('getSettingBool("fewer_lookups_done")', service)


class SubtitleSizeTests(unittest.TestCase):
    """Kozie 1.7: subtitle size is a choice (Small 38, Medium 44, Large 50, Extra large 56)."""

    def test_named_sizes(self):
        self.assertEqual(appearance.SUBTITLE_SIZES,
                         (("Small", 26), ("Medium", 30), ("Large", 36), ("Extra large", 42)))
        with FakeRPC({"subtitles.fontsize": 36}):
            self.assertEqual(appearance.subtitle_size(), ("Large", 36))
        with FakeRPC({"subtitles.fontsize": 47}):
            self.assertEqual(appearance.subtitle_size()[0], "47 px")

    def test_next_size_wraps(self):
        with FakeRPC({"subtitles.fontsize": 30}) as rpc:
            self.assertEqual(appearance.next_subtitle_size(), "Large")
            self.assertEqual(rpc.values["subtitles.fontsize"], 36)
            appearance.next_subtitle_size()
            self.assertEqual(appearance.next_subtitle_size(), "Small")
            self.assertEqual(rpc.values["subtitles.fontsize"], 26)
        with FakeRPC({"subtitles.fontsize": 33}) as rpc:  # an in-between size steps to the next one up
            self.assertEqual(appearance.next_subtitle_size(), "Large")

    def test_earlier_kozie_sizes_move_down_once(self):
        for old, new in ((38, 26), (44, 30), (50, 36), (56, 42)):
            with FakeRPC({"subtitles.fontsize": old}) as rpc:
                self.assertTrue(appearance.smaller_subtitles_2())
                self.assertEqual(rpc.values["subtitles.fontsize"], new)
        with FakeRPC({"subtitles.fontsize": 47}) as rpc:  # someone's own size: left alone
            self.assertTrue(appearance.smaller_subtitles_2())
            self.assertEqual(rpc.values["subtitles.fontsize"], 47)

    def test_only_kozie_sizes_written(self):
        with FakeRPC({"subtitles.fontsize": 44}):
            with self.assertRaises(ValueError):
                appearance.set_subtitle_size(200)

    def test_old_kozie_default_shrinks_once_others_kept(self):
        with FakeRPC({"subtitles.fontsize": 50}) as rpc:
            self.assertTrue(appearance.smaller_default_subtitles())
            self.assertEqual(rpc.values["subtitles.fontsize"], 44)
        for own in (38, 42, 56, 60):
            with FakeRPC({"subtitles.fontsize": own}) as rpc:
                appearance.smaller_default_subtitles()
                self.assertEqual(rpc.values["subtitles.fontsize"], own)
        service = open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8").read()
        self.assertIn('_once("subs_size17_done", appearance.smaller_default_subtitles)', service)



class LowercaseContrastTests(unittest.TestCase):
    def test_old_name_moves_once(self):
        with FakeRPC({"lookandfeel.skincolors": "High contrast"}) as rpc:
            self.assertTrue(appearance.lowercase_contrast_file())
            self.assertEqual(rpc.values["lookandfeel.skincolors"], "high contrast")
        with FakeRPC({"lookandfeel.skincolors": "SKINDEFAULT"}) as rpc:
            self.assertTrue(appearance.lowercase_contrast_file())
            self.assertEqual(rpc.values["lookandfeel.skincolors"], "SKINDEFAULT")
