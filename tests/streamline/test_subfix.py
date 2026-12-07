# -*- coding: utf-8 -*-
"""Subtitle files that read right (subfix.py, 2.9.0) and the plain subtitle look (appearance.py)."""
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

from resources.lib import appearance, subfix  # noqa: E402

LONG = "I never thought I would see the day when the whole town came out to the harbour at night"


class Wrap(unittest.TestCase):
    def test_short_lines_untouched(self):
        self.assertEqual(subfix.wrap_text("Hello there.\nGeneral Kenobi."), ["Hello there.", "General Kenobi."])

    def test_long_line_becomes_two_even_lines(self):
        lines = subfix.wrap_text("I never thought I would see the day when the whole town came out")
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(len(l) <= 42 for l in lines))
        self.assertLessEqual(abs(len(lines[0]) - len(lines[1])), 12)

    def test_very_long_text_still_within_limit(self):
        lines = subfix.wrap_text(LONG)
        self.assertTrue(all(len(l) <= 42 for l in lines))
        self.assertEqual(" ".join(lines), LONG)

    def test_no_word_left_alone_on_a_line(self):
        lines = subfix.wrap_text(LONG)
        self.assertEqual(len(lines), 3)
        self.assertGreater(min(len(l) for l in lines), 20)

    def test_tags_are_not_counted(self):
        text = "<i>A line that is exactly forty characters.</i>"
        self.assertEqual(subfix.wrap_text(text), [text])

    def test_speaker_lines_stay_apart(self):
        lines = subfix.wrap_text("- Are you coming with us tonight or are you staying home?\n- Staying.")
        self.assertEqual(lines[-1], "- Staying.")
        self.assertTrue(lines[0].startswith("- Are"))
        self.assertTrue(all(len(l) <= 42 for l in lines))

    def test_custom_limit(self):
        self.assertTrue(all(len(l) <= 32 for l in subfix.wrap_text(LONG, 32)))


class Srt(unittest.TestCase):
    SRT = "1\n00:00:01,000 --> 00:00:03,000\n%s\n\n2\n00:00:04,000 --> 00:00:05,000\nShort.\n" % LONG

    def test_rewrap_keeps_numbers_and_times(self):
        out, changed = subfix.fix_text(self.SRT, "srt")
        self.assertTrue(changed)
        self.assertIn("00:00:01,000 --> 00:00:03,000", out)
        self.assertIn("\n\n2\n00:00:04,000 --> 00:00:05,000\nShort.", out)

    def test_file_copy_only_when_needed(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "a.en.srt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SRT)
            out = subfix.fix_file(src, os.path.join(d, "tidy"))
            self.assertNotEqual(out, src)
            ok = os.path.join(d, "b.srt")
            with open(ok, "w", encoding="utf-8") as f:
                f.write("1\n00:00:01,000 --> 00:00:02,000\nFine.\n")
            self.assertEqual(subfix.fix_file(ok, os.path.join(d, "tidy")), ok)
            self.assertEqual(subfix.fix_file(src, os.path.join(d, "tidy"), 0), src)
            ass = os.path.join(d, "c.ass")
            open(ass, "w").close()
            self.assertEqual(subfix.fix_file(ass, os.path.join(d, "tidy")), ass)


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




class SplitCueTests(unittest.TestCase):
    """Jimmy, 5 Dec 2026: two-line subtitles read bottom to top. Some files split one subtitle
    into two cues with the same timing, and players stack the second cue above the first."""

    SPLIT = ("1\r\n00:00:01,000 --> 00:00:03,000\r\nHi, how are you,\r\n\r\n"
             "2\r\n00:00:01,001 --> 00:00:03,000\r\nwhat have you been up to?\r\n\r\n"
             "3\r\n00:00:04,000 --> 00:00:05,000\r\nFine.\r\n")

    def test_split_cues_join_in_reading_order(self):
        new, changed = subfix.fix_text(self.SPLIT, "srt")
        self.assertTrue(changed)
        self.assertIn("00:00:01,000 --> 00:00:03,000\nHi, how are you,\nwhat have you been up to?\n", new)
        self.assertTrue(new.startswith("1\n"))
        self.assertIn("\n\n2\n00:00:04,000 --> 00:00:05,000\nFine.\n", new)

    def test_joined_even_with_line_length_off(self):
        _, changed = subfix.fix_text(self.SPLIT, "srt", 0)
        self.assertTrue(changed)

    def test_back_to_back_cues_stay_apart(self):
        src = ("1\n00:00:01,000 --> 00:00:02,000\nOne.\n\n"
               "2\n00:00:02,000 --> 00:00:03,000\nTwo.\n")
        new, changed = subfix.fix_text(src, "srt")
        self.assertFalse(changed)
        self.assertEqual(new.count("-->"), 2)

    def test_tidy_file_written_for_split_cues(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "Film.en.srt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SPLIT)
            out = subfix.fix_file(src, os.path.join(d, "tidy"), 0)
            self.assertNotEqual(out, src)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read().count("-->"), 2)


class PickedByHandTests(unittest.TestCase):
    def test_only_files_saved_since_the_video_started(self):
        from resources.lib import subtitles
        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, "Old.en.srt")
            new = os.path.join(d, "TempSubtitle.en.srt")
            for p in (old, new, os.path.join(d, "notes.txt")):
                open(p, "w").close()
            os.utime(old, (1000, 1000))
            seen = set()
            self.assertEqual(subtitles.new_downloads([(d, False)], 2000, seen), [new])
            self.assertEqual(subtitles.new_downloads([(d, False)], 2000, seen), [])   # once only


class Overlaps(unittest.TestCase):
    """2.9.0: two people talking read top to bottom in speaking order, whatever the timing."""

    def fix(self, text, kind="srt"):
        return subfix.fix_text(text, kind)[0]

    def test_same_start_different_end_two_speakers(self):
        out = self.fix("1\n00:00:01,000 --> 00:00:03,000\nWhere were you?\n\n"
                       "2\n00:00:01,000 --> 00:00:02,500\nOut.\n")
        self.assertEqual(out.count("-->"), 1)
        self.assertIn("00:00:01,000 --> 00:00:03,000\n- Where were you?\n- Out.\n", out)

    def test_interruption_reads_in_speaking_order(self):
        out = self.fix("1\n00:00:01,000 --> 00:00:04,000\nI came back for you.\n\n"
                       "2\n00:00:02,000 --> 00:00:03,000\nYou did?\n")
        self.assertIn("00:00:02,000 --> 00:00:03,000\n- I came back for you.\n- You did?\n", out)
        self.assertIn("00:00:01,000 --> 00:00:02,000\nI came back for you.\n", out)

    def test_existing_dashes_kept_once(self):
        out = self.fix("1\n00:00:01,000 --> 00:00:03,000\n-Hi.\n\n2\n00:00:01,000 --> 00:00:03,000\n-Hey.\n")
        self.assertIn("-Hi.\n-Hey.\n", out)

    def test_sloppy_overlap_is_cut_not_stacked(self):
        out = self.fix("1\n00:00:01,000 --> 00:00:03,100\nFirst.\n\n2\n00:00:03,000 --> 00:00:05,000\nSecond.\n")
        self.assertIn("00:00:01,000 --> 00:00:03,000\nFirst.\n", out)
        self.assertEqual(out.count("-->"), 2)

    def test_signs_on_top_stay_apart(self):
        out = self.fix("1\n00:00:01,000 --> 00:00:05,000\n{\\an8}SEOUL, 1998\n\n"
                       "2\n00:00:02,000 --> 00:00:03,000\nI'm home.\n")
        self.assertIn("{\\an8}SEOUL, 1998", out)
        self.assertIn("\nI'm home.\n", out)
        self.assertNotIn("- I'm home.", out)

    def test_each_speaker_wrapped_on_their_own(self):
        long = "I never thought I would see the day when the whole town came out"
        out = self.fix("1\n00:00:01,000 --> 00:00:03,000\n%s.\n\n2\n00:00:01,000 --> 00:00:03,000\nMe neither.\n" % long)
        body = out.split("\n", 2)[2].strip().split("\n")
        self.assertTrue(all(subfix.visible_len(l) <= 42 for l in body))
        self.assertEqual(body[-1], "- Me neither.")

    def test_webvtt_becomes_subrip(self):
        out = self.fix("WEBVTT\n\nNOTE x\n\n00:01.000 --> 00:03.000 line:10%\n<v Ana>Top <i>text</i> &amp; more\n\n"
                       "00:04.000 --> 00:05.000\n<c.yellow>Bottom</c>\n", "vtt")
        self.assertIn("00:00:01,000 --> 00:00:03,000\n{\\an8}Top <i>text</i> & more\n", out)
        self.assertIn("00:00:04,000 --> 00:00:05,000\nBottom\n", out)

    def test_a_whole_film_is_quick(self):
        import time
        parts, t = [], 0
        for i in range(2000):
            parts.append("%d\n%s --> %s\nLine %d." % (i + 1, subfix._stamp(t), subfix._stamp(t + 3000), i))
            t += 1500   # every cue overlaps the next
        t0 = time.time()
        subfix.fix_text("\n\n".join(parts), "srt")
        self.assertLess(time.time() - t0, 2.0)


class Watcher(unittest.TestCase):
    """2.9.0: subtitle files saved anywhere a subtitle add-on keeps them."""

    def test_add_on_download_folders_are_searched(self):
        from resources.lib import subtitles
        with tempfile.TemporaryDirectory() as d:
            deep = os.path.join(d, "temp", "tmpab12")
            os.makedirs(deep)
            got = os.path.join(deep, "Show.S01E01.srt")
            open(got, "w").close()
            open(os.path.join(deep, "readme.nfo"), "w").close()
            os.makedirs(os.path.join(d, "kozie-subs"))
            open(os.path.join(d, "kozie-subs", "mine.srt"), "w").close()
            seen = set()
            self.assertEqual(subtitles.new_downloads([(d, True)], 0, seen), [got])
            self.assertEqual(subtitles.new_downloads([(d, False)], 0, set()), [])

    def test_the_file_being_shown(self):
        from resources.lib import subtitles
        files = ["/v/Film.en.srt", "/v/Film.ko.srt"]
        self.assertEqual(subtitles.pick_beside(files, {"ko", "kor"}), "/v/Film.ko.srt")
        self.assertIsNone(subtitles.pick_beside(files, {"fr"}))
        self.assertEqual(subtitles.pick_beside(["/v/Film.srt"], set()), "/v/Film.srt")
        self.assertEqual(subtitles.pick_beside(["/v/Film.English.srt", "/v/Film.Korean.srt"],
                                               {"en", "eng", "english"}), "/v/Film.English.srt")



class OnlyWhenNeeded(unittest.TestCase):
    """2.9.1: Kozie searches only when the video has no subtitles of its own to use."""

    def test_local_subtitles(self):
        from resources.lib import subtitles
        en = {"en", "eng", "english"}
        self.assertTrue(subtitles.local_subtitles([{"language": "eng", "name": "English"}], en))
        self.assertTrue(subtitles.local_subtitles([{"language": "", "name": "(External)"}], en))
        self.assertTrue(subtitles.local_subtitles([{"language": "und", "name": "Track 1"}], en))
        self.assertFalse(subtitles.local_subtitles([{"language": "kor", "name": "Korean"}], en))
        self.assertFalse(subtitles.local_subtitles([{"language": "eng", "name": "English", "isforced": True}], en))
        self.assertFalse(subtitles.local_subtitles([{"language": "eng", "name": "English (Forced)"}], en))
        self.assertFalse(subtitles.local_subtitles([], en))

    def test_a4k_stops_searching_on_its_own(self):
        from unittest import mock
        from resources.lib import subtitles
        store = {"general.auto_search": True}

        class A4k:
            def getSettingBool(self, k):
                return store[k]

            def setSettingBool(self, k, v):
                store[k] = v
        me = mock.Mock()
        me.getSettingBool.return_value = True
        with mock.patch.object(subtitles, "addon", return_value=me), \
                mock.patch.object(subtitles, "a4k_installed", return_value=True), \
                mock.patch("xbmcaddon.Addon", return_value=A4k()):
            self.assertTrue(subtitles.one_searcher())
            self.assertFalse(store["general.auto_search"])
            self.assertFalse(subtitles.one_searcher())      # already off
        me.getSettingBool.return_value = False               # Kozie's own off: hands off
        store["general.auto_search"] = True
        with mock.patch.object(subtitles, "addon", return_value=me), \
                mock.patch.object(subtitles, "a4k_installed", return_value=True), \
                mock.patch("xbmcaddon.Addon", return_value=A4k()):
            self.assertFalse(subtitles.one_searcher())
            self.assertTrue(store["general.auto_search"])


if __name__ == "__main__":
    unittest.main()

