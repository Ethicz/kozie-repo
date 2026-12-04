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


class NoTextUnderStreamButtons(unittest.TestCase):
    """The audio and subtitle buttons are icons only, and their icons stay level."""

    FILES = ("VideoOSD.xml", "Custom_1146_OSD_AudioStreams.xml", "Custom_1147_OSD_SubtitleStreams.xml")

    def test_no_language_labels(self):
        for name in self.FILES:
            text = read(XML, name)
            with self.subTest(file=name):
                self.assertNotIn("VideoPlayer.AudioLanguage,[UPPERCASE]", text)
                self.assertNotIn("Label_OSD_SubtitlesLanguage", text)

    def test_icons_not_nudged_up(self):
        # The record button keeps its own nudge; the audio and subtitle buttons must not have one.
        for name in self.FILES:
            conds = re.findall(r'<param name="iconoffset_condition">([^<]*)</param>', read(XML, name))
            with self.subTest(file=name):
                self.assertFalse([c for c in conds if "Audio" in c or "Subtitles" in c])


class StreamRows(unittest.TestCase):
    def setUp(self):
        self.layouts = read(XML, "Includes_Layouts.xml")

    def test_tick_takes_the_highlighted_rows_tint(self):
        row = block(self.layouts, '<include name="Kozie_Layout_StreamRow">', "</definition>")
        self.assertIn("<texture>buttons/check-on.png</texture>", row)
        self.assertNotIn('colordiffuse="main_fg_100">buttons/check-on.png', row)

    def test_commentary_and_described_tracks_are_named(self):
        note = block(self.layouts, '<variable name="Kozie_StreamNote">', "</variable>")
        self.assertLess(note.index("commentary"), note.index("channels"))
        self.assertLess(note.index("descri"), note.index("channels"))


class OpenButtonIcon(unittest.TestCase):
    def test_icon_is_dark_while_its_list_is_open(self):
        osd = read(XML, "Includes_OSD.xml")
        overlay = block(osd, '<include name="OSD_Button_Icon_Overlay">', "</definition>")
        self.assertIn('<param name="open_condition">false</param>', overlay)
        self.assertIn("Control.HasFocus($PARAM[id]) | [$PARAM[open_condition]]", overlay)
        real = block(osd, '<include name="OSD_CustomDialog_RealButton">', "</definition>")
        self.assertIn("Control.HasFocus(620$PARAM[id])", real)


class StatusLabels(unittest.TestCase):
    def test_clock_hides_an_empty_temperature(self):
        var = block(read(XML, "Includes_Furniture.xml"), '<variable name="Furniture_Header_Right_Temperature">', "</variable>")
        self.assertIn("Weather.IsFetched", var)

    def test_full_cache_is_not_shown(self):
        var = block(read(XML, "Includes_Labels.xml"), '<variable name="Label_OSD_Header">', "</variable>")
        self.assertIn("Player.Caching + Integer.IsLess(Player.CacheLevel,100)", var)


class SubtitleSizeNoPopup(unittest.TestCase):
    def test_size_change_shows_no_notification(self):
        default = read(HELPER, "default.py")
        branch = block(default, 'if action == "subs_size_next":', "\n    if ")
        self.assertNotIn("notify", branch)


if __name__ == "__main__":
    unittest.main()
