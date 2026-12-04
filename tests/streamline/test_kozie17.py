# -*- coding: utf-8 -*-
"""Kozie 1.7: lighter on memory, calm playback start, stream lists above their buttons, clean stream tags."""
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
XML = os.path.join(SKIN, "1080i")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def skin(name):
    return read(XML, name)


def include_def(name):
    for f in sorted(os.listdir(XML)):
        if not f.endswith(".xml"):
            continue
        for inc in ET.parse(os.path.join(XML, f)).getroot().iter("include"):
            if inc.get("name") == name:
                return inc
    raise AssertionError("include %s not found" % name)


class MemoryTests(unittest.TestCase):
    def test_rows_do_not_preload_offscreen_cards(self):
        core = include_def("List_Core")
        params = {p.get("name"): p.text for p in core.findall("param")}
        self.assertEqual(params["preloaditems"], "0")
        spotlight = ET.tostring(include_def("Hub_Spotlight_List"), encoding="unicode")
        self.assertIn("<preloaditems>0</preloaditems>", spotlight)

    def test_blur_is_off_for_new_and_existing_installs(self):
        text = read(SKIN, "shortcuts", "skinvariables-startup.json")
        json.loads(text)
        self.assertNotIn("Skin.SetBool(TMDbHelper.EnableBlur)", text)
        self.assertIn('"rules": ["!Skin.HasSetting(Kozie.Lite17)"]', text)
        block = text[text.index("Kozie.Lite17") - 80:text.index("Kozie.Lite17") + 200]
        self.assertIn("Skin.Reset(TMDbHelper.EnableBlur)", block)


class PlaybackStartTests(unittest.TestCase):
    def test_cover_window(self):
        root = ET.parse(os.path.join(XML, "Custom_1196_Kozie_PlaybackCover.xml")).getroot()
        self.assertEqual((root.get("type"), root.get("id")), ("dialog", "1196"))
        visible = root.find("visible").text
        for cond in ("Player.HasVideo", "!Window.IsVisible(fullscreenvideo)", "!Window.IsVisible(1123)",
                     "String.IsEmpty(Window(Home).Property(Kozie.PlayerShown))"):
            self.assertIn(cond, visible)

    def test_cover_flag_set_and_cleared(self):
        self.assertIn("SetProperty(Kozie.PlayerShown,1,Home)", skin("VideoFullScreen.xml"))
        hub = ET.tostring(include_def("Hub_Onload"), encoding="unicode")
        self.assertIn('<onload condition="!Player.HasMedia">ClearProperty(Kozie.PlayerShown,Home)</onload>', hub)
        service = read(HELPER, "resources", "lib", "service.py")
        self.assertIn('clearProperty("Kozie.PlayerShown")', service)
        self.assertIn("def onPlayBackStopped", service)
        self.assertNotIn("def onPlayBackEnded", service)  # playlists go straight to the next episode
        self.assertIn('setProperty("Kozie.PlayerShown", "1")', service)  # safety net

    def test_seekbar_ignores_startup_buffering(self):
        text = skin("DialogSeekBar.xml")
        self.assertIn("[[Player.Caching | Player.Seeking | Player.HasPerformedSeek(2)] + "
                      "[!String.IsEmpty(Window(Home).Property(Kozie.PlayerSettled)) | !Player.HasVideo]]", text)
        self.assertNotIn("| Player.Caching | Player.Seeking | Player.HasPerformedSeek(2) |", text)
        self.assertIn("AlarmClock(KozieSettle,SetProperty(Kozie.PlayerSettled,1,Home),00:04,silent)",
                      skin("VideoFullScreen.xml"))


class StreamListTests(unittest.TestCase):
    def test_list_sits_above_its_buttons(self):
        row = include_def("OSD_Stream_Row")
        params = {p.get("name"): p.text for p in row.findall("param")}
        self.assertEqual((params["list_top"], params["kozie_gate"]), ("420", "true"))
        text = ET.tostring(row, encoding="unicode")
        self.assertIn("SetProperty(Kozie.StreamListOpen,1,Home)", text)
        self.assertIn("ClearProperty(Kozie.StreamListOpen,Home)", text)
        selector = ET.tostring(include_def("OSD_Stream_Selector"), encoding="unicode")
        self.assertNotIn("OSD_Stream_Spotlight", selector)

    def test_list_only_shows_when_entered(self):
        gate = ET.tostring(include_def("Kozie_OSD_StreamGate"), encoding="unicode")
        self.assertIn('condition="String.IsEmpty(Window(Home).Property(Kozie.StreamListOpen))"', gate)
        self.assertIn("Kozie.StreamListOpen", skin("Includes_Expressions.xml"))
        for name in ("Custom_1146_OSD_AudioStreams.xml", "Custom_1147_OSD_SubtitleStreams.xml",
                     "Custom_1148_OSD_VideoStreams.xml"):
            self.assertIn("<onunload>ClearProperty(Kozie.StreamListOpen,Home)</onunload>", skin(name))

    def test_player_info_keeps_its_layout(self):
        text = skin("Dialog_DialogProcessInfo.xml")
        self.assertIn('<param name="kozie_gate">false</param>', text)


class TagTests(unittest.TestCase):
    def test_tag_text_uses_the_outline_fonts_metrics(self):
        fonts = skin("Includes_Font.xml")
        for name in ("font_hint_bold_tag", "font_tiny_bold_tag"):
            block = re.search(r"<name>%s</name>\s*<filename>([^<]+)</filename>" % name, fonts)
            self.assertIsNotNone(block, name)
            self.assertEqual(block.group(1), "Inter-Bold.ttf")
        tags = ET.tostring(include_def("Object_Tags"), encoding="unicode")
        self.assertIn("<font>$PARAM[font]_tag</font>", tags)
        self.assertIn("<font>$PARAM[font]_lines</font>", tags)
        info = ET.tostring(include_def("Info_Line_Tags"), encoding="unicode")
        self.assertIn('<param name="font">$PARAM[font]_tag</param>', info)


if __name__ == "__main__":
    unittest.main()


class RowsTests(unittest.TestCase):
    PRESET = os.path.join(SKIN, "shortcuts", "presets", "kozie")

    def rows(self, name):
        with open(os.path.join(self.PRESET, name), encoding="utf-8") as f:
            return json.load(f)

    def test_home_has_seven_rows(self):
        rows = self.rows("skinvariables-shortcut-homewidgets.json")
        self.assertEqual([r["label"] for r in rows], [
            "Continue Watching", "Top 10 TV Shows Today", "Trending Now", "Top 10 Movies Today",
            "New Episodes", "K-Dramas", "Movie Genres"])

    def test_wide_cards_only_where_they_earn_it(self):
        for name in ("skinvariables-shortcut-homewidgets.json", "skinvariables-shortcut-1101widgets.json",
                     "skinvariables-shortcut-1102widgets.json"):
            for r in self.rows(name):
                style = r.get("widget_style", "")
                self.assertNotEqual(style, "", (name, r["label"]))  # blank means wide cards
                if style == "Landscape":
                    self.assertTrue("Continue" in r["label"] or "Genres" in r["label"], (name, r["label"]))

    def test_existing_installs_get_the_new_rows_once(self):
        text = read(SKIN, "shortcuts", "skinvariables-startup.json")
        self.assertIn('"!Skin.HasSetting(Kozie.Preset17)"', text)
        self.assertIn("&skin={SkinFolder}.kozie16&force=True", text)
        self.assertIn("Skin.SetBool(Kozie.Preset17)", text)
        self.assertNotIn("Skin.SetBool(TMDbHelper.EnableCrop)", text)
        self.assertIn("Skin.Reset(TMDbHelper.EnableCrop)", text)


class CleanStreamPanelTests(unittest.TestCase):
    """Kozie 1.7.1: Audio/Subtitles lists are one clean line per track."""

    def test_player_lists_use_the_clean_rows(self):
        row = include_def("OSD_Stream_Row")
        params = {p.get("name"): p.text for p in row.findall("param")}
        self.assertEqual(params["layout"], "Kozie_Layout_StreamRow")
        self.assertEqual(params["list_w"], "osd_kozie_streamrow_w")
        for name in ("Dialog_DialogProcessInfo.xml", "Custom_1148_OSD_VideoStreams.xml"):
            self.assertIn('<param name="layout">Layout_StreamRow</param>', skin(name))

    def test_clean_row_has_no_flags_radios_or_tags(self):
        text = ET.tostring(include_def("Kozie_Layout_StreamRow"), encoding="unicode")
        for clutter in ("flags/", "check-off", "Object_Tags", "Part_List_Checkmark", "Label_StreamRow_Detail"):
            self.assertNotIn(clutter, text)
        self.assertIn("$VAR[Kozie_StreamRow_Name]", text)
        self.assertIn("$VAR[Kozie_StreamNote]", text)

    def test_language_names(self):
        text = skin("Includes_Layouts.xml")
        self.assertIn('String.IsEqual(ListItem.Label,eng) | String.IsEqual(ListItem.Label,en)">English</value>', text)
        self.assertIn('String.IsEqual(ListItem.Label,kor) | String.IsEqual(ListItem.Label,ko)">Korean</value>', text)

    def test_subtitles_off_row(self):
        subs = skin("Custom_1147_OSD_SubtitleStreams.xml")
        self.assertIn('<param name="off_row">true</param>', subs)
        self.assertIn('<param name="toggle">false</param>', subs)
        osd = skin("Includes_OSD.xml")
        self.assertIn("$EXP[Kozie_StreamRow_IsOff] + VideoPlayer.SubtitlesEnabled\">Action(ShowSubtitles)", osd)
        self.assertIn("+ !$EXP[Kozie_StreamRow_IsOff]\">Runscript(script.skinvariables", osd)

    def test_list_steps_aside_for_the_timing_ruler(self):
        hide = ET.tostring(include_def("Kozie_OSD_StreamHideForSlider"), encoding="unicode")
        self.assertIn("!$EXP[Exp_OSD_SliderVisible]", hide)
