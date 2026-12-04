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

    def test_service_listens(self):
        with open(os.path.join(HELPER, "resources", "lib", "service.py"), encoding="utf-8") as f:
            self.assertIn("search.on_notification(sender, method)", f.read())


if __name__ == "__main__":
    unittest.main()
