# -*- coding: utf-8 -*-
"""Kozie Next's Search page keyboard: the query Kozie Helper keeps (search.py)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import search  # noqa: E402


class SearchKeyTests(unittest.TestCase):
    def test_typing(self):
        q = ""
        for key in ("n", "o", "s", "space", "space", "f"):
            q = search.apply(q, key)
        self.assertEqual(q, "nos f")                       # one space, never two

    def test_punctuation_keys(self):
        q = ""
        for key in ("o", "apos", "b", "dash", "w", "amp"):
            q = search.apply(q, key)
        self.assertEqual(q, "o'b-w&")

    def test_delete_and_clear(self):
        self.assertEqual(search.apply("nosf", "del"), "nos")
        self.assertEqual(search.apply("", "del"), "")
        self.assertEqual(search.apply("nosf", "clear"), "")

    def test_no_leading_space_unknown_keys_or_overflow(self):
        self.assertEqual(search.apply("", "space"), "")
        self.assertEqual(search.apply("ab", "drop table"), "ab")
        self.assertEqual(search.apply("ab", ","), "ab")
        full = "a" * search.MAX_LEN
        self.assertEqual(search.apply(full, "b"), full)

    def test_only_kozie_search_notifications(self):
        self.assertEqual(search.key_from("Kozie", "Other.SearchKey_a"), "a")
        self.assertEqual(search.key_from("Kozie", "Other.SearchKey_del"), "del")
        self.assertIsNone(search.key_from("someone", "Other.SearchKey_a"))
        self.assertIsNone(search.key_from("Kozie", "Other.Something"))

    def test_spoken_words_become_a_query(self):
        self.assertEqual(search.spoken("  The   Office "), "the office")
        self.assertEqual(search.spoken(None), "")
        self.assertEqual(len(search.spoken("word " * 40)), search.MAX_LEN)

    def test_voice_notification(self):
        self.assertTrue(search.is_voice("Kozie", "Other.SearchVoice"))
        self.assertFalse(search.is_voice("someone", "Other.SearchVoice"))
        self.assertFalse(search.is_voice("Kozie", "Other.SearchKey_a"))
        self.assertIsNone(search.key_from("Kozie", "Other.SearchVoice"))   # not a key press

    def test_voice_keymap_holds_ok_on_the_search_page_only(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(os.path.join(HELPER, "resources", "keymaps", search.VOICE_KEYMAP)).getroot()
        sections = [el.tag for el in root]
        self.assertEqual(sections, ["window1103"])          # Custom_1103_Search.xml, nowhere else
        keys = root.find("window1103/keyboard")
        for el in keys:
            self.assertEqual(el.get("mod"), "longpress")       # a short OK still types
            self.assertEqual(el.text, "NotifyAll(Kozie,SearchVoice)")
        self.assertEqual(sorted(el.tag for el in keys), ["enter", "return"])

    def test_voice_keymap_only_installed_for_kozie_next(self):
        import tempfile
        import xbmc
        import xbmcvfs
        with tempfile.TemporaryDirectory() as tmp:
            old_skin, old_path = xbmc.getSkinDir, xbmcvfs.translatePath
            xbmcvfs.translatePath = lambda p: os.path.join(tmp, "keymaps") + os.sep
            target = os.path.join(tmp, "keymaps", search.VOICE_KEYMAP)
            try:
                xbmc.getSkinDir = lambda: "skin.streamline"
                self.assertFalse(search.sync_voice_keymap(HELPER))
                self.assertFalse(os.path.exists(target))
                xbmc.getSkinDir = lambda: "skin.kozie"
                self.assertTrue(search.sync_voice_keymap(HELPER))
                self.assertTrue(os.path.exists(target))
                self.assertFalse(search.sync_voice_keymap(HELPER))   # unchanged: no keymap reload
                xbmc.getSkinDir = lambda: "skin.streamline"
                self.assertTrue(search.sync_voice_keymap(HELPER))
                self.assertFalse(os.path.exists(target))
            finally:
                xbmc.getSkinDir, xbmcvfs.translatePath = old_skin, old_path

    def test_search_page_number_matches_the_keymap(self):
        skin = os.path.join(HELPER, "..", "..", "next", "skin.kozie", "1080i", "Custom_1103_Search.xml")
        with open(skin, encoding="utf-8") as f:
            self.assertIn('id="1103"', f.read())

    def test_service_listens(self):
        with open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("search.on_notification(sender, method, ", text)
        self.assertIn("search.sync_voice_keymap(", text)


if __name__ == "__main__":
    unittest.main()
