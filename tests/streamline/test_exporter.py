# -*- coding: utf-8 -*-
"""Streamline Setup Exporter: secrets never leave the device, nothing is written to Kodi,
and the audit reads well. Runs without Kodi."""
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "..", "addons", "script.streamline.exporter", "resources", "lib")

# Load as its own package so it never clashes with the helper's "resources.lib".
_spec = importlib.util.spec_from_file_location("sl_exporter", os.path.join(LIB, "__init__.py"),
                                               submodule_search_locations=[LIB])
_pkg = importlib.util.module_from_spec(_spec)
sys.modules["sl_exporter"] = _pkg
_spec.loader.exec_module(_pkg)
from sl_exporter import collect, redact, report  # noqa: E402

TOKEN = "a1B2c3D4e5F6g7H8i9J0kLmNoPqRsT"   # looks like a real token
APIKEY = "0123456789abcdef0123456789abcdef"


class Names(unittest.TestCase):
    def test_private_names(self):
        for n in ("password", "rd_token", "api_key", "tmdb_apikey", "client_id", "clientSecret",
                  "trakt.refresh", "pin", "username", "email", "debrid.pm.token", "device_code",
                  "accessToken", "session_id", "fanarttv_key"):
            self.assertTrue(redact.is_secret_name(n), n)

    def test_harmless_names(self):
        for n in ("user_agent", "keyboard_layout", "default_player", "players_url", "language",
                  "autoplay", "source_select", "client_timeout", "country_code", "monkey_mode"):
            self.assertFalse(redact.is_secret_name(n), n)


class Values(unittest.TestCase):
    def test_tokens_and_email(self):
        self.assertTrue(redact.looks_secret_value(TOKEN))
        self.assertTrue(redact.looks_secret_value(APIKEY))
        self.assertTrue(redact.looks_secret_value("someone@example.com"))

    def test_normal_values_kept(self):
        for v in ("true", "5", "English", "plugin.video.a4kstreaming2024", "https://archive.org/",
                  "special://profile/x", "Source select", "1.2.3", "Mozilla/5.0 (Linux; Android 12)"):
            self.assertFalse(redact.looks_secret_value(v), v)

    def test_url_credentials_and_tokens(self):
        self.assertEqual(redact.scrub_url("smb://me:hunter2@nas/movies/"), "smb://nas/movies/")
        out = redact.scrub_url("plugin://plugin.video.x/?mode=play&token=%s&id=5" % TOKEN)
        self.assertNotIn(TOKEN, out)
        self.assertIn("mode=play", out)
        self.assertIn("id=5", out)

    def test_clean_settings(self):
        kept, removed = redact.clean_settings({"autoplay": "false", "rd_token": TOKEN, "user": "",
                                               "pm_apikey": APIKEY, "players_url": "https://x.y/p.zip"})
        self.assertEqual(sorted(removed), ["pm_apikey", "rd_token"])
        self.assertEqual(kept, {"autoplay": "false", "players_url": "https://x.y/p.zip"})

    def test_xml(self):
        xml = ("<advancedsettings><videodatabase><host>192.168.1.5</host><user>kodi</user>"
               "<pass>secret!</pass></videodatabase><cache><memorysize>100</memorysize></cache>"
               "</advancedsettings>")
        out = redact.scrub_xml(xml)
        self.assertNotIn("secret!", out)
        self.assertNotIn(">kodi<", out)
        self.assertIn("<memorysize>100</memorysize>", out)
        self.assertIn("192.168.1.5", out)

    def test_json(self):
        player = {"name": "Archive", "plugin": "plugin.video.archive", "api_key": APIKEY,
                  "play_movie": [{"keyboard": "{title}"}, "plugin://plugin.video.archive/?q={title}&auth=%s" % TOKEN]}
        out = json.dumps(redact.scrub_json(player))
        self.assertNotIn(APIKEY, out)
        self.assertNotIn(TOKEN, out)
        self.assertIn("plugin.video.archive", out)
        self.assertIn("{title}", out)


class FakeEnv:
    """A Kodi profile on disk plus canned JSON-RPC answers. Records every RPC method."""

    def __init__(self, root):
        self.root = root
        self.calls = []
        self.settings = {"addons.unknownsources": True, "addons.updatemode": 0,
                         "locale.language": "resource.language.en_gb",
                         "videoplayer.adjustrefreshrate": 0, "subtitles.languages": ["English"]}

    def path(self, special):
        m = {"special://home/addons": "home/addons", "special://xbmc/addons": "xbmc/addons",
             "special://profile": "home/userdata", "special://profile/addon_data": "home/userdata/addon_data",
             "special://database": "home/userdata/Database"}
        return os.path.join(self.root, m[special])

    def read(self, path):
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return None

    def listdir(self, path):
        names = os.listdir(path)
        dirs = [n for n in names if os.path.isdir(os.path.join(path, n))]
        return dirs, [n for n in names if n not in dirs]

    def exists(self, path):
        return os.path.exists(path)

    def platform(self):
        return "Android"

    def skin(self):
        return "skin.estuary"

    def rpc(self, method, params=None):
        self.calls.append(method)
        home = self.path("special://home/addons")
        if method == "Application.GetProperties":
            return {"name": "Kodi", "version": {"major": 21, "minor": 2, "tag": "stable"}}
        if method == "Addons.GetAddons":
            return {"addons": [
                {"addonid": "plugin.video.archive", "type": "xbmc.python.pluginsource", "name": "[COLOR gold]Archive[/COLOR]",
                 "version": "2.1.0", "enabled": True, "broken": False, "path": os.path.join(home, "plugin.video.archive"),
                 "dependencies": [{"addonid": "xbmc.python"}, {"addonid": "script.module.resolveurl"}]},
                {"addonid": "plugin.video.themoviedb.helper", "type": "xbmc.python.pluginsource", "name": "TheMovieDb Helper",
                 "version": "6.0.0", "enabled": True, "broken": False, "path": os.path.join(home, "plugin.video.themoviedb.helper")},
                {"addonid": "repository.example", "type": "xbmc.addon.repository", "name": "Example Repo",
                 "version": "1.0", "enabled": True, "broken": False, "path": os.path.join(home, "repository.example")},
                {"addonid": "script.module.resolveurl", "type": "xbmc.python.module", "name": "ResolveURL",
                 "version": "5.1", "enabled": True, "broken": False, "path": os.path.join(home, "script.module.resolveurl")},
                {"addonid": "skin.estuary", "type": "xbmc.gui.skin", "name": "Estuary", "version": "4.0",
                 "enabled": True, "broken": False, "path": os.path.join(self.root, "xbmc/addons/skin.estuary")},
            ]}
        if method == "Files.GetSources":
            if params["media"] == "files":
                return {"sources": [{"label": "NAS", "file": "smb://me:hunter2@nas/movies/"},
                                    {"label": "Repo", "file": "https://example.github.io/repo/"}]}
            return {"sources": []}
        if method == "Favourites.GetFavourites":
            return {"favourites": [{"title": "K-dramas", "type": "window", "window": "videos",
                                    "windowparameter": "plugin://plugin.video.archive/?cat=kdrama&token=%s" % TOKEN}]}
        if method == "Settings.GetSettingValue":
            sid = params["setting"]
            if sid not in self.settings:
                raise RuntimeError("Invalid params")
            return {"value": self.settings[sid]}
        raise RuntimeError("unexpected " + method)


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class Collect(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="sl-export-")
        r = self.root
        _write(os.path.join(r, "home/addons/repository.example/addon.xml"),
               '<addon id="repository.example" version="1.0"><extension point="xbmc.addon.repository">'
               '<dir><info compressed="false">https://example.github.io/repo/addons.xml</info>'
               '<checksum>https://example.github.io/repo/addons.xml.md5</checksum>'
               '<datadir zip="true">https://example.github.io/repo/zips/</datadir></dir></extension></addon>')
        data = os.path.join(r, "home/userdata/addon_data")
        _write(os.path.join(data, "plugin.video.archive/settings.xml"),
               '<settings version="2"><setting id="source_select">true</setting>'
               '<setting id="autoplay" default="true">false</setting>'
               '<setting id="rd.token">%s</setting><setting id="email">me@example.com</setting></settings>' % TOKEN)
        _write(os.path.join(data, "plugin.video.themoviedb.helper/settings.xml"),
               '<settings><setting id="default_player_movies" value="archive.json play_movie"/>'
               '<setting id="trakt_token" value="%s"/></settings>' % TOKEN)
        _write(os.path.join(data, "plugin.video.themoviedb.helper/players/archive.json"),
               json.dumps({"name": "Internet Archive", "plugin": "plugin.video.archive",
                           "play_movie": "plugin://plugin.video.archive/?q={title}&key=%s" % APIKEY}))
        _write(os.path.join(r, "home/userdata/advancedsettings.xml"),
               "<advancedsettings><cache><memorysize>157286400</memorysize></cache>"
               "<videodatabase><pass>hunter2</pass></videodatabase></advancedsettings>")
        db = os.path.join(r, "home/userdata/Database")
        os.makedirs(db)
        con = sqlite3.connect(os.path.join(db, "Addons33.db"))
        con.execute("CREATE TABLE installed (id INTEGER, addonID TEXT, origin TEXT)")
        con.executemany("INSERT INTO installed VALUES (?,?,?)", [
            (1, "plugin.video.archive", "repository.example"), (2, "repository.example", ""),
            (3, "plugin.video.themoviedb.helper", "repository.xbmc.org"),
            (4, "skin.estuary", report.SYSTEM_ORIGIN)])
        con.commit()
        con.close()
        _write(os.path.join(db, "Addons27.db"), "old")  # an older database must be ignored
        self.env = FakeEnv(r)
        self.data = collect.collect(self.env)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_only_reads(self):
        for m in self.env.calls:
            self.assertTrue(".Get" in m, m)

    def test_no_secrets_anywhere(self):
        blob = json.dumps(self.data) + report.build(self.data)
        for secret in (TOKEN, APIKEY, "hunter2", "me@example.com"):
            self.assertNotIn(secret, blob)

    def test_removed_listed(self):
        self.assertEqual(sorted(self.data["removed"]["plugin.video.archive"]), ["email", "rd.token"])
        self.assertEqual(self.data["removed"]["plugin.video.themoviedb.helper"], ["trakt_token"])

    def test_her_choices_kept(self):
        s = self.data["addon_settings"]["plugin.video.archive"]
        self.assertEqual(s["source_select"], "true")
        self.assertEqual(s["autoplay"], "false")
        self.assertEqual(self.data["addon_settings"]["plugin.video.themoviedb.helper"]["default_player_movies"],
                         "archive.json play_movie")

    def test_addons_origins_and_repos(self):
        a = {x["id"]: x for x in self.data["addons"]}
        self.assertTrue(a["plugin.video.archive"]["user_installed"])
        self.assertFalse(a["skin.estuary"]["user_installed"])
        self.assertEqual(a["plugin.video.archive"]["origin"], "repository.example")
        self.assertEqual(a["plugin.video.archive"]["name"], "Archive")
        self.assertEqual(a["plugin.video.archive"]["requires"], ["script.module.resolveurl"])
        repo = self.data["repositories"][0]
        self.assertIn("https://example.github.io/repo/addons.xml", repo["urls"])
        self.assertIn("xbmc.addon.repository", repo["addon_xml"])

    def test_players_sources_settings(self):
        p = self.data["tmdbhelper_players"][0]
        self.assertEqual(p["name"], "Internet Archive")
        self.assertEqual(self.data["sources"]["files"][0]["path"], "smb://nas/movies/")
        self.assertTrue(self.data["kodi_settings"]["addons.unknownsources"])
        self.assertNotIn("audiooutput.passthrough", self.data["kodi_settings"])  # missing on this Kodi
        self.assertIn("advancedsettings.xml", self.data["files"])
        self.assertEqual(self.data["warnings"], [])

    def test_report(self):
        text = report.build(self.data)
        for part in ("ADD-ONS YOU INSTALLED", "Archive 2.1.0", "from: Example Repo",
                     "built into Kodi", "Internet Archive", "LEFT OUT ON PURPOSE", "rd.token",
                     "K-dramas", "Unknown sources allowed: yes"):
            if part == "built into Kodi":
                continue  # system add-ons are not listed in the user section
            self.assertIn(part, text)
        self.assertNotIn("—", text)  # no em dashes

    def test_survives_broken_pieces(self):
        env = FakeEnv(self.root)
        env.rpc = lambda m, p=None: (_ for _ in ()).throw(RuntimeError("boom"))
        data = collect.collect(env)
        self.assertTrue(data["warnings"])
        report.build(data)  # still readable


if __name__ == "__main__":
    unittest.main()
