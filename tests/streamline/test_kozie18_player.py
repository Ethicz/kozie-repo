# -*- coding: utf-8 -*-
"""Kozie 1.8 player look: fixes found by playing a many-track test video on Kodi 21."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
XML = os.path.join(ROOT, "addons", "skin.streamline", "1080i")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def block(text, start_marker, end_marker):
    start = text.index(start_marker)
    return text[start:text.index(end_marker, start)]


class SubtitleSizeNoPopup(unittest.TestCase):
    def test_size_change_shows_no_notification(self):
        default = read(HELPER, "resources", "lib", "actions.py")
        branch = block(default, 'if action == "subs_size_next":', "\n    if ")
        self.assertNotIn("notify", branch)


if __name__ == "__main__":
    unittest.main()
