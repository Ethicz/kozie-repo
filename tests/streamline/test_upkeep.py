# -*- coding: utf-8 -*-
"""Kozie 2.0.4 (Jimmy, 5 Dec 2026): English first, picture sizes for smooth scrolling, and a
picture cache that is tidied every few days."""
import json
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

from resources.lib import upkeep  # noqa: E402
from test_team_e import FakeRPC  # noqa: E402


class EnglishTests(unittest.TestCase):
    def test_audio_subtitles_and_downloads(self):
        with FakeRPC({"locale.audiolanguage": "mediadefault", "locale.subtitlelanguage": "original",
                      "subtitles.languages": ["Spanish"]}) as rpc:
            self.assertTrue(upkeep.english_first())
            self.assertEqual(rpc.values["locale.audiolanguage"], "English")
            self.assertEqual(rpc.values["locale.subtitlelanguage"], "English")
            self.assertEqual(rpc.values["subtitles.languages"], ["English", "Spanish"])

    def test_kodi_not_answering_tries_again_later(self):
        with FakeRPC({}):
            self.assertIsNone(upkeep.english_first())


class PictureSizeTests(unittest.TestCase):
    def test_new_file(self):
        text = upkeep.merged_settings("")
        self.assertIn("<imageres>540</imageres>", text)
        self.assertIn("<fanartres>720</fanartres>", text)

    def test_her_own_settings_and_notes_are_kept(self):
        mine = ('<advancedsettings version="1.0">\n  <!-- my buffer -->\n'
                '  <cache><memorysize>104857600</memorysize></cache>\n  <imageres>1080</imageres>\n'
                '</advancedsettings>')
        text = upkeep.merged_settings(mine)
        self.assertIn("<memorysize>104857600</memorysize>", text)
        self.assertIn("my buffer", text)
        self.assertIn("<imageres>540</imageres>", text)
        self.assertEqual(text.count("<imageres>"), 1)

    def test_a_file_kozie_cannot_read_is_left_alone(self):
        self.assertIsNone(upkeep.merged_settings("<advancedsettings><broken>"))
        self.assertIsNone(upkeep.merged_settings("<something/>"))

    def test_written_with_a_backup(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "advancedsettings.xml")
            with open(path, "w") as f:
                f.write("<advancedsettings><loglevel>1</loglevel></advancedsettings>")
            with mock.patch.object(upkeep.xbmcvfs, "translatePath", return_value=path):
                self.assertTrue(upkeep.lighter_pictures())
            self.assertTrue(os.path.exists(path + upkeep.BACKUP_SUFFIX))
            with open(path) as f:
                self.assertIn("<loglevel>1</loglevel>", f.read())


class TidyTests(unittest.TestCase):
    def test_due_every_few_days(self):
        day = 86400
        self.assertTrue(upkeep.due("", 10 * day))
        self.assertFalse(upkeep.due(str(9 * day), 10 * day))
        self.assertTrue(upkeep.due(str(7 * day), 10 * day))

    def test_removes_unused_and_stops_when_a_video_starts(self):
        calls = []

        def rpc(method, params=None):
            calls.append((method, params))
            if method == "Textures.GetTextures":
                self.assertEqual(params["filter"]["field"], "lastused")
                # Kodi refuses "textureid" as a field (it always sends the id): found on the test copy
                self.assertNotIn("textureid", params["properties"])
                return {"textures": [{"textureid": i} for i in range(120)]}
            return {}
        playing = iter([False, False, True])
        monitor = mock.Mock(waitForAbort=mock.Mock(return_value=False))
        with mock.patch.object(upkeep.kodi, "jsonrpc", side_effect=rpc), \
                mock.patch.object(upkeep.kodi, "cond", side_effect=lambda c: next(playing)):
            removed = upkeep.tidy_pictures(monitor=monitor, now=1e9)
        self.assertEqual(removed, 2 * upkeep.BATCH)   # stopped at the third batch: a video started
        self.assertEqual(sum(1 for m, _ in calls if m == "Textures.RemoveTexture"), removed)


if __name__ == "__main__":
    unittest.main()


class AmericanEnglish(unittest.TestCase):
    """Kodi's own words in American English, once, only from Kodi's default English (UK)."""

    def _run(self, language, has_us=True, put_ok=True):
        with mock.patch.object(upkeep.appearance, "get", return_value=language), \
                mock.patch.object(upkeep.appearance, "put", return_value=put_ok) as put, \
                mock.patch.object(upkeep.kodi, "has_addon", return_value=has_us):
            return upkeep.american_english(), put

    def test_switches_from_uk(self):
        done, put = self._run("resource.language.en_gb")
        self.assertTrue(done)
        put.assert_called_once_with("locale.language", "resource.language.en_us")

    def test_leaves_other_languages(self):
        done, put = self._run("resource.language.es_es")
        self.assertTrue(done)
        put.assert_not_called()

    def test_waits_for_the_language_pack(self):
        done, put = self._run("resource.language.en_gb", has_us=False)
        self.assertIsNone(done)
        put.assert_not_called()

    def test_kodi_not_answering(self):
        done, _ = self._run(None)
        self.assertIsNone(done)


class LookAmericanEnglish(unittest.TestCase):
    """Look > American English: installs Kodi's English (US) pack only when she asks."""

    def test_on_installs_then_switches(self):
        have = iter([False, True, True])
        with mock.patch.object(upkeep.kodi, "has_addon", side_effect=lambda _a: next(have)), \
                mock.patch.object(upkeep.kodi, "run_and_wait") as run, \
                mock.patch.object(upkeep.appearance, "put", return_value=True) as put:
            self.assertTrue(upkeep.set_us_english(True))
        run.assert_called_once()
        put.assert_called_once_with("locale.language", "resource.language.en_us")

    def test_on_declined_changes_nothing(self):
        with mock.patch.object(upkeep.kodi, "has_addon", return_value=False), \
                mock.patch.object(upkeep.kodi, "run_and_wait"), \
                mock.patch.object(upkeep.appearance, "put") as put:
            self.assertFalse(upkeep.set_us_english(True))
        put.assert_not_called()

    def test_off_goes_back_to_uk(self):
        with mock.patch.object(upkeep.appearance, "put", return_value=True) as put:
            self.assertTrue(upkeep.set_us_english(False))
        put.assert_called_once_with("locale.language", "resource.language.en_gb")
