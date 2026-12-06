# -*- coding: utf-8 -*-
"""Kozie Backup 1.1.0: new Kodi profiles set up like the main one (profiles.py)."""
import os
import sqlite3
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.kozie.backup", "resources")))

from lib import archive, profiles  # noqa: E402

PROFILES = """<profiles><profile><id>0</id><name>Master user</name>
<directory pathversion="1">special://masterprofile/</directory></profile>
<profile><id>1</id><name>Mom</name><directory pathversion="1">special://masterprofile/profiles/Mom/</directory></profile>
<profile><id>2</id><name>Kid</name><directory pathversion="1">profiles/Kid/</directory></profile>
<profile><id>3</id><name>Odd</name><directory pathversion="1">special://home/elsewhere/</directory></profile>
</profiles>"""


def make_db(path, rows):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE installed (id INTEGER PRIMARY KEY, addonID TEXT, enabled BOOLEAN, "
               "installDate TEXT, lastUpdated TEXT, lastUsed TEXT, origin TEXT, disabledReason INTEGER)")
    db.executemany("INSERT INTO installed (addonID, enabled, disabledReason) VALUES (?,?,0)", rows)
    db.commit()
    db.close()


class Profiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, "Database"))
        self.master_db = os.path.join(self.root, "Database", "Addons33.db")
        make_db(self.master_db, [("skin.streamline", 1), ("script.streamline.helper", 1), ("plugin.x", 0)])

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_other_profiles(self):
        got = profiles.read_profiles(PROFILES, self.root)
        self.assertEqual([n for n, _ in got], ["Mom", "Kid"])
        self.assertEqual(got[0][1], os.path.normpath(os.path.join(self.root, "profiles", "Mom")))

    def test_turns_on_what_the_main_profile_has_on(self):
        folder = os.path.join(self.root, "profiles", "Mom", "Database")
        os.makedirs(folder)
        make_db(os.path.join(folder, "Addons33.db"), [("skin.streamline", 0), ("script.streamline.helper", 0), ("plugin.x", 0)])
        self.assertEqual(profiles.turn_on_addons(self.master_db, folder), 2)
        db = sqlite3.connect(os.path.join(folder, "Addons33.db"))
        self.assertEqual(dict(db.execute("SELECT addonID, enabled FROM installed")),
                         {"skin.streamline": 1, "script.streamline.helper": 1, "plugin.x": 0})
        db.close()

    def test_no_database_yet_gets_a_copy(self):
        folder = os.path.join(self.root, "profiles", "Kid", "Database")
        self.assertEqual(profiles.turn_on_addons(self.master_db, folder), -1)
        self.assertTrue(os.path.isfile(os.path.join(folder, "Addons33.db")))

    def test_prepare_once(self):
        folder = os.path.join(self.root, "profiles", "Mom")
        os.makedirs(folder)
        with open(os.path.join(folder, "guisettings.xml"), "w") as f:
            f.write('<settings version="2"><setting id="lookandfeel.skin" default="true">skin.estuary</setting></settings>')
        manifest = {"addons": {"script.streamline.helper": {}, "skin.streamline": {}},
                    "kodi_settings": {"subtitles.fontsize": 42, "subtitles.languages": ["English"]}}
        files = {"addon_data/script.streamline.helper/settings.xml": b"<settings/>",
                 "addon_data/skin.streamline/settings.xml": b"<settings/>",
                 archive.FAVOURITES: b"<favourites/>"}
        os.makedirs(os.path.join(folder, "addon_data", "skin.streamline"))   # already has its own
        with open(os.path.join(folder, "addon_data", "skin.streamline", "settings.xml"), "w") as f:
            f.write("mine")
        self.assertTrue(profiles.prepare(folder, self.master_db, manifest, files, "skin.streamline"))
        gui = {s.get("id"): s.text for s in ET.parse(os.path.join(folder, "guisettings.xml")).getroot().iter("setting")}
        self.assertEqual(gui["lookandfeel.skin"], "skin.streamline")
        self.assertEqual(gui["subtitles.fontsize"], "42")
        self.assertNotIn("subtitles.languages", gui)
        with open(os.path.join(folder, "addon_data", "skin.streamline", "settings.xml")) as f:
            self.assertEqual(f.read(), "mine")                       # never overwritten
        self.assertTrue(os.path.isfile(os.path.join(folder, "addon_data", "script.streamline.helper", "settings.xml")))
        self.assertTrue(os.path.isfile(os.path.join(folder, "addon_data", *profiles.NEW_PERSON)))
        self.assertTrue(os.path.isfile(os.path.join(folder, "favourites.xml")))
        self.assertFalse(profiles.prepare(folder, self.master_db, manifest, files, "skin.streamline"))


if __name__ == "__main__":
    unittest.main()
