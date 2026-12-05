# -*- coding: utf-8 -*-
"""Subtitle line length (sublines.py) and the plain subtitle look (appearance.py)."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.abspath(os.path.join(HERE, "..", "..", "addons", "script.streamline.helper"))
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import appearance, sublines  # noqa: E402

LONG = "I never thought I would see the day when the whole town came out to the harbour at night"


class Wrap(unittest.TestCase):
    def test_short_lines_untouched(self):
        self.assertEqual(sublines.wrap_text("Hello there.\nGeneral Kenobi."), ["Hello there.", "General Kenobi."])

    def test_long_line_becomes_two_even_lines(self):
        lines = sublines.wrap_text("I never thought I would see the day when the whole town came out")
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(len(l) <= 42 for l in lines))
        self.assertLessEqual(abs(len(lines[0]) - len(lines[1])), 12)

    def test_very_long_text_still_within_limit(self):
        lines = sublines.wrap_text(LONG)
        self.assertTrue(all(len(l) <= 42 for l in lines))
        self.assertEqual(" ".join(lines), LONG)

    def test_no_word_left_alone_on_a_line(self):
        lines = sublines.wrap_text(LONG)
        self.assertEqual(len(lines), 3)
        self.assertGreater(min(len(l) for l in lines), 20)

    def test_tags_are_not_counted(self):
        text = "<i>A line that is exactly forty characters.</i>"
        self.assertEqual(sublines.wrap_text(text), [text])

    def test_speaker_lines_stay_apart(self):
        lines = sublines.wrap_text("- Are you coming with us tonight or are you staying home?\n- Staying.")
        self.assertEqual(lines[-1], "- Staying.")
        self.assertTrue(lines[0].startswith("- Are"))
        self.assertTrue(all(len(l) <= 42 for l in lines))

    def test_custom_limit(self):
        self.assertTrue(all(len(l) <= 32 for l in sublines.wrap_text(LONG, 32)))


class Srt(unittest.TestCase):
    SRT = "1\n00:00:01,000 --> 00:00:03,000\n%s\n\n2\n00:00:04,000 --> 00:00:05,000\nShort.\n" % LONG

    def test_rewrap_keeps_numbers_and_times(self):
        out, changed = sublines.rewrap_srt(self.SRT)
        self.assertEqual(changed, 1)
        self.assertIn("00:00:01,000 --> 00:00:03,000", out)
        self.assertIn("\n\n2\n00:00:04,000 --> 00:00:05,000\nShort.", out)

    def test_file_copy_only_when_needed(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "a.en.srt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SRT)
            out = sublines.rewrap_file(src, os.path.join(d, "tidy"))
            self.assertNotEqual(out, src)
            ok = os.path.join(d, "b.srt")
            with open(ok, "w", encoding="utf-8") as f:
                f.write("1\n00:00:01,000 --> 00:00:02,000\nFine.\n")
            self.assertEqual(sublines.rewrap_file(ok, os.path.join(d, "tidy")), ok)
            self.assertEqual(sublines.rewrap_file(src, os.path.join(d, "tidy"), 0), src)
            ass = os.path.join(d, "c.ass")
            open(ass, "w").close()
            self.assertEqual(sublines.rewrap_file(ass, os.path.join(d, "tidy")), ass)


class PlainLook(unittest.TestCase):
    def test_no_outline_no_blur(self):
        values = {s: v for s, _, v in appearance.SUBTITLES}
        self.assertEqual(values["subtitles.bordersize"], 0)
        self.assertEqual(values["subtitles.blur"], 0)
        self.assertEqual(values["subtitles.backgroundtype"], 1)  # never a box

    def test_old_look_moves_to_plain(self):
        saved = dict(appearance.__dict__)
        store = {"subtitles.bordersize": 25, "subtitles.blur": 15, "subtitles.shadowopacity": 80}
        appearance.get = store.get
        appearance.put = lambda s, v: store.__setitem__(s, v) or True
        try:
            changed = appearance.apply_plain_subtitles()
        finally:
            appearance.get, appearance.put = saved["get"], saved["put"]
        self.assertEqual(store["subtitles.bordersize"], 0)
        self.assertEqual(store["subtitles.blur"], 0)
        self.assertEqual(store["subtitles.shadowopacity"], 80)  # someone chose 80: left alone
        self.assertEqual(sorted(changed), ["subtitles.blur", "subtitles.bordersize"])


if __name__ == "__main__":
    unittest.main()
