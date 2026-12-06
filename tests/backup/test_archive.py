# -*- coding: utf-8 -*-
"""Kozie Backup (addons/script.kozie.backup): what a backup keeps, what it leaves out, and that
a restore can't be made to write anywhere else."""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.kozie.backup"))
sys.path.insert(0, os.path.join(ADDON, "resources", "lib"))

import archive  # noqa: E402

TMDB = """<settings version="2">
    <setting id="trakt_token">{"access_token": "abc", "refresh_token": "def"}</setting>
    <setting id="omdb_apikey">k123</setting>
    <setting id="fanarttv_clientkey" default="true"></setting>
    <setting id="default_player_movies">plugin.video.pov_play.json</setting>
    <setting id="widgets_nextepisodes">true</setting>
</settings>"""


def _box(root):
    tm = os.path.join(root, "plugin.video.themoviedb.helper")
    os.makedirs(os.path.join(tm, "players"))
    os.makedirs(os.path.join(tm, "database_07"))
    os.makedirs(os.path.join(tm, "pickle"))
    with open(os.path.join(tm, "settings.xml"), "w") as f:
        f.write(TMDB)
    with open(os.path.join(tm, "players", "pov.json"), "w") as f:
        f.write("{}")
    with open(os.path.join(tm, "database_07", "ItemDetails.db"), "w") as f:
        f.write("x")
    with open(os.path.join(tm, "pickle", "cache"), "w") as f:
        f.write("x")
    kh = os.path.join(root, "script.streamline.helper")
    os.makedirs(kh)
    with open(os.path.join(kh, "trakt_token.json"), "w") as f:
        f.write("{}")
    with open(os.path.join(kh, "rows.json"), "w") as f:
        f.write("[]")


class Secrets(unittest.TestCase):
    def test_recognised(self):
        for sid in ("trakt_token", "omdb_apikey", "fanarttv_clientkey", "rd.token", "rd.client_id",
                    "pm.secret", "parental_pin", "tmdb_user_token_access", "api_key"):
            self.assertTrue(archive.is_secret(sid), sid)
        for sid in ("default_player_movies", "widgets_nextepisodes", "monitor_userslug", "keyboard",
                    "passthrough", "subtitles_language", "contextmenu_refresh_details", "session_length"):
            self.assertFalse(archive.is_secret(sid), sid)

    def test_strip_blanks_only_secrets(self):
        text, blanked = archive.strip_secrets(TMDB)
        values = archive.read_settings(text)
        self.assertEqual(values["trakt_token"], "")
        self.assertEqual(values["omdb_apikey"], "")
        self.assertEqual(values["default_player_movies"], "plugin.video.pov_play.json")
        self.assertEqual(sorted(blanked), ["omdb_apikey", "trakt_token"])

    def test_merge_keeps_the_box_sign_in(self):
        merged = archive.merge_settings({"trakt_token": "", "a": "1"}, {"trakt_token": "mine"}, {"trakt_token"})
        self.assertEqual(merged, {"a": "1"})


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        _box(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def _names(self, data):
        return sorted(zipfile.ZipFile(io.BytesIO(data)).namelist())

    def test_keeps_settings_and_players_not_caches(self):
        data, manifest = archive.build([("plugin.video.themoviedb.helper", "6.22.7")], self.root, {"a": 1})
        names = self._names(data)
        self.assertIn("addon_data/plugin.video.themoviedb.helper/settings.xml", names)
        self.assertIn("addon_data/plugin.video.themoviedb.helper/players/pov.json", names)
        self.assertFalse(any("database" in n or "pickle" in n for n in names))
        self.assertFalse(manifest["secrets_included"])

    def test_sign_ins_left_out_by_default(self):
        data, _ = archive.build([("plugin.video.themoviedb.helper", ""), ("script.streamline.helper", "")],
                                self.root, {})
        z = zipfile.ZipFile(io.BytesIO(data))
        self.assertNotIn("abc", z.read("addon_data/plugin.video.themoviedb.helper/settings.xml").decode())
        self.assertNotIn("addon_data/script.streamline.helper/trakt_token.json", z.namelist())
        self.assertIn("addon_data/script.streamline.helper/rows.json", z.namelist())

    def test_sign_ins_when_asked(self):
        data, manifest = archive.build([("plugin.video.themoviedb.helper", "")], self.root, {}, include_secrets=True)
        z = zipfile.ZipFile(io.BytesIO(data))
        self.assertIn("abc", z.read("addon_data/plugin.video.themoviedb.helper/settings.xml").decode())
        self.assertTrue(manifest["secrets_included"])

    def test_round_trip(self):
        data, _ = archive.build([("plugin.video.themoviedb.helper", "")], self.root,
                                {"subtitles.fontsize": 44, "network.httpproxyserver": "x"})
        manifest, files = archive.open_backup(data)
        self.assertIn("addon_data/plugin.video.themoviedb.helper/settings.xml", files)
        self.assertEqual(manifest["kodi_settings"], {"subtitles.fontsize": 44})  # only known settings


def _zip(entries, manifest=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(archive.MANIFEST, json.dumps(manifest or {"kind": "kozie-backup", "format": 1,
                                                            "addons": {"plugin.video.themoviedb.helper": {}}}))
        for name, data in entries.items():
            z.writestr(name, data)
    return buf.getvalue()


class SafeRestore(unittest.TestCase):
    def test_refuses_climbing_out(self):
        for name in ("addon_data/plugin.video.themoviedb.helper/../../guisettings.xml",
                     "/etc/passwd", "C:/Windows/x", "addon_data\\plugin.video.themoviedb.helper\\x"):
            with self.assertRaises(archive.BadBackup, msg=name):
                archive.open_backup(_zip({name: "x"}))

    def test_refuses_other_addons_and_files(self):
        for name in ("addon_data/script.evil/settings.xml", "userdata/guisettings.xml", "addons/x/default.py"):
            with self.assertRaises(archive.BadBackup, msg=name):
                archive.open_backup(_zip({name: "x"}))

    def test_refuses_non_backups(self):
        with self.assertRaises(archive.BadBackup):
            archive.open_backup(b"not a zip")
        with self.assertRaises(archive.BadBackup):
            archive.open_backup(_zip({}, {"kind": "something-else"}))
        with self.assertRaises(archive.BadBackup):
            archive.open_backup(_zip({}, {"kind": "kozie-backup", "format": 1, "addons": {"../x": {}}}))

    def test_refuses_huge(self):
        big = _zip({"addon_data/plugin.video.themoviedb.helper/a.json": "0" * (archive.MAX_TOTAL + 1)})
        with self.assertRaises(archive.BadBackup):
            archive.open_backup(big)

    def test_target_stays_inside(self):
        root = os.path.join(tempfile.gettempdir(), "addon_data")
        p = archive.target_path("addon_data/plugin.video.themoviedb.helper/players/a.json", root, "/u")
        self.assertTrue(p.startswith(root))
        self.assertEqual(archive.target_path(archive.FAVOURITES, root, "/u"), os.path.join("/u", "favourites.xml"))


if __name__ == "__main__":
    unittest.main()


class NewProfileSetup(unittest.TestCase):
    """Kozie Backup 1.1.0: a new profile's setup keeps sign-ins except Trakt's."""

    def test_keeps_sign_ins_but_not_trakts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            def put(addon, rel, text):
                p = os.path.join(root, addon, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
            put("plugin.video.themoviedb.helper", "settings.xml",
                '<settings version="2"><setting id="trakt_token">T1</setting>'
                '<setting id="fanarttv_clientkey">F1</setting><setting id="widgets_nextpage">true</setting></settings>')
            put("script.module.tmdbhelper.sync.trakt", "settings.xml",
                '<settings version="2"><setting id="token">T2</setting></settings>')
            put("script.module.tmdbhelper.sync.trakt", "token.json", "{}")
            data, manifest = archive.build(
                [("plugin.video.themoviedb.helper", "6"), ("script.module.tmdbhelper.sync.trakt", "1")],
                root, {}, include_secrets=True, keep_out=archive.trakt_signin)
            z = zipfile.ZipFile(io.BytesIO(data))
            tm = z.read("addon_data/plugin.video.themoviedb.helper/settings.xml").decode()
            self.assertIn("F1", tm)                     # other sign-ins come along
            self.assertNotIn("T1", tm)                  # Trakt's doesn't
            tr = z.read("addon_data/script.module.tmdbhelper.sync.trakt/settings.xml").decode()
            self.assertNotIn("T2", tr)
            self.assertNotIn("addon_data/script.module.tmdbhelper.sync.trakt/token.json", z.namelist())
            self.assertIn("trakt_token", manifest["addons"]["plugin.video.themoviedb.helper"]["blanked"])
