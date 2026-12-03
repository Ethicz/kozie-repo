# -*- coding: utf-8 -*-
"""Kozie 1.2 Team D: title page (DialogVideoInfo), player controls (VideoOSD), Up Next and skip popups."""
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
XML = os.path.join(SKIN, "1080i")

TEAM_D_FILES = [
    "DialogVideoInfo.xml", "Includes_DialogInfo.xml", "Includes_Info.xml", "VideoOSD.xml", "Includes_OSD.xml",
    "Custom_1193_VideoOSDInfo.xml", "DialogSeekBar.xml", "VideoFullScreen.xml",
    "script-upnext-upnext.xml", "script-upnext-stillwatching.xml", "script-upnext-skip.xml",
    "script-jellyfin-skip.xml", "script-plex-skip_marker.xml",
] + sorted(f for f in os.listdir(XML) if f.startswith("Custom_114") and "_OSD_" in f)


def read(name):
    with open(os.path.join(XML, name), encoding="utf-8") as handle:
        return handle.read()


def parse(name):
    return ET.parse(os.path.join(XML, name)).getroot()


def all_skin_xml():
    for name in sorted(os.listdir(XML)):
        if name.endswith(".xml"):
            yield name, parse(name)


def definitions(tag):
    """Every <include name>, <variable name> or <expression name> in the skin."""
    names = set()
    for _, root in all_skin_xml():
        for node in root.iter(tag):
            if node.get("name"):
                names.add(node.get("name"))
    return names


def include_def(name):
    for _, root in all_skin_xml():
        for node in root.iter("include"):
            if node.get("name") == name:
                return node
    raise AssertionError("include %s not found" % name)


def pills(grouplist):
    """(id, params) of the Kozie_Info_Pill includes in a grouplist, in order."""
    out = []
    for inc in grouplist.findall("include"):
        if inc.get("content") == "Kozie_Info_Pill":
            params = {p.get("name"): (p.text or "") for p in inc.findall("param")}
            out.append((params["id"], params))
    return out


class FilesTests(unittest.TestCase):
    def test_team_d_files_parse(self):
        for name in TEAM_D_FILES:
            with self.subTest(name=name):
                parse(name)

    def test_kozie_names_used_are_defined(self):
        """Every Kozie include, variable and expression used in Team D files exists somewhere in the skin."""
        includes, variables, expressions = definitions("include"), definitions("variable"), definitions("expression")
        for name in TEAM_D_FILES:
            text = read(name)
            for inc in re.findall(r'<include(?: content="(Kozie_[^"]+)"|>(Kozie_[^<]+)</include>)', text):
                inc = inc[0] or inc[1]
                self.assertTrue(inc in includes, "%s uses missing include %s" % (name, inc))
            for var in re.findall(r"\$VAR\[(Kozie_[^\],]+)", text):
                if "$PARAM" in var:
                    continue
                self.assertTrue(var in variables, "%s uses missing variable %s" % (name, var))
            for exp in re.findall(r"\$EXP\[(Kozie_[A-Za-z0-9_]+)\]", text):
                self.assertTrue(exp in expressions, "%s uses missing expression %s" % (name, exp))

    def test_osd_caption_variables_for_every_slot(self):
        variables = definitions("variable")
        for slot in range(6001, 6009):
            self.assertIn("Kozie_OSD_Caption_%d" % slot, variables)


class TitlePageTests(unittest.TestCase):
    def setUp(self):
        self.root = parse("Includes_DialogInfo.xml")
        details = include_def("DialogInfo_VideoDetails")
        self.buttons = [g for g in details.iter("control") if g.get("id") == "9000"][0]

    def test_play_is_first_and_focused_on_open(self):
        dialog = parse("DialogVideoInfo.xml")
        default = dialog.find("include[@content='Object_DefaultControl']")
        params = {p.get("name"): p.text for p in default.findall("param")}
        self.assertEqual(params["defaultcontrol"], "8000")
        self.assertEqual(params["always"], "true")
        hidden = [c for c in dialog.iter("control") if c.get("id") == "8000"][0]
        self.assertIn("SetFocus(4001)", [o.text for o in hidden.findall("onfocus")])
        order = [pid for pid, _ in pills(self.buttons)]
        self.assertEqual(order[0], "4001")
        self.assertEqual(pills(self.buttons)[0][1].get("primary"), "true")

    def test_button_order_play_mylist_trailer_episodes_more(self):
        order = [pid for pid, _ in pills(self.buttons)]
        # Sources (4007, Kozie Playback) sits right after Play and only shows when that add-on is enabled.
        self.assertEqual(order, ["4001", "4007", "4006", "4003", "4002", "4004", "4005"])
        labels = {pid: p.get("label") for pid, p in pills(self.buttons)}
        self.assertEqual(labels["4007"], "Sources")
        self.assertIn("System.AddonIsEnabled(plugin.video.kozie)", dict(pills(self.buttons))["4007"].get("visible", ""))
        self.assertEqual(labels["4003"], "My List")
        self.assertEqual(labels["4004"], "Episodes")
        self.assertEqual(labels["4005"], "More")
        self.assertEqual(labels["4006"], "Start over")

    def test_primary_label_says_play_resume_or_episode(self):
        var = [v for v in self.root.iter("variable") if v.get("name") == "Kozie_Info_Primary_Label"][0]
        values = [v.text for v in var.findall("value")]
        self.assertEqual(values[-1], "Play")  # the plain default
        self.assertTrue(any(v.startswith("Resume S") for v in values))
        self.assertIn("Resume", values)
        self.assertTrue(any(v.startswith("Play S") for v in values))
        self.assertIn("Episodes", values)
        self.assertIsNone(var.findall("value")[-1].get("condition"))

    def test_resume_plays_without_asking(self):
        primary = include_def("Kozie_Info_Primary_OnClick")
        clicks = " ".join(o.text for o in primary.findall("onclick"))
        self.assertIn("resume=true", clicks)
        self.assertIn("$VAR[Action_DialogInfo_PlayMedia]", clicks)

    def test_buttons_go_down_to_episodes_then_cast(self):
        nav = include_def("Kozie_Info_Buttons_OnDown")
        downs = [o.text for o in nav.findall("ondown")]
        # Up next (5017) first when this show has one, then seasons, then cast
        self.assertEqual(downs, ["SetFocus(5017)", "SetFocus(5018)", "SetFocus(5029)"])
        self.assertEqual(self.buttons.find("include").text, "Kozie_Info_Buttons_OnDown")
        # no artwork slide on Left/Right from the buttons: Left on Play does nothing surprising
        self.assertNotIn("DialogInfo_ArtworkSlideOpen", ET.tostring(self.buttons, encoding="unicode"))

    def test_show_episodes_come_before_cast(self):
        widgets = include_def("DialogInfo_VideoWidgets")
        text = ET.tostring(widgets, encoding="unicode")
        self.assertLess(text.index("<param name=\"categoryid\">5018</param>"), text.index("DialogInfo_CrewWidget"))

    def test_trakt_comments_only_with_trakt_module(self):
        text = read("Includes_DialogInfo.xml")
        self.assertNotIn("<content>$VAR[Path_VideoInfo_OnlineComments]</content>", text)
        var = [v for v in self.root.iter("variable") if v.get("name") == "Kozie_Path_VideoInfo_Comments"][0]
        first = var.findall("value")[0]
        self.assertEqual(first.get("condition"), "System.AddonIsEnabled(script.module.tmdbhelper.sync.trakt)")
        self.assertIn("Null.xsp", var.findall("value")[-1].text)

    def test_more_lists_everything_except_own_buttons(self):
        overflow = include_def("DialogInfo_VideoButtons_Overflow")
        names = [i.text for i in overflow.findall("include")]
        self.assertNotIn("DialogInfo_VideoButtons_Trailer", names)
        self.assertNotIn("DialogInfo_VideoButtons_Trakt", names)
        self.assertIn("DialogInfo_VideoButtons_Wikipedia", names)

    def test_page_clears_the_side_rail(self):
        text = read("DialogVideoInfo.xml")
        self.assertEqual(text.count("<include>Kozie_Info_Rail_Slide</include>"), 2)
        slide = include_def("Kozie_Info_Rail_Slide").find("animation")
        self.assertIn("Window.IsVisible(1182)", slide.get("condition"))

    def test_pill_style_matches_kozie(self):
        pill = ET.tostring(include_def("Kozie_Info_Pill"), encoding="unicode")
        self.assertIn("extras/kozie/pill.png", pill)
        self.assertIn("fff20d30", pill)  # brand red primary
        self.assertIn('<focusedcolor>ff000000</focusedcolor>', pill)  # white pill, black text when focused


class PlayerTests(unittest.TestCase):
    def setUp(self):
        self.osd = parse("VideoOSD.xml")

    def buttons(self):
        return [c for c in self.osd.iter("control") if c.get("type") == "button" and c.get("id", "").startswith("600")]

    def test_play_pause_focused_by_default(self):
        default = self.osd.find("defaultcontrol")
        self.assertEqual(default.text, "6001")
        self.assertEqual(default.get("always"), "true")

    def test_at_most_six_controls_by_default(self):
        always = [b.get("id") for b in self.buttons() if b.find("visible") is None]
        self.assertEqual(always, ["6001", "6002", "6003", "6004", "6006", "6007"])
        for b in self.buttons():
            if b.get("id") in ("6005", "6008"):
                self.assertEqual(b.find("visible").text, "$EXP[Kozie_OSD_AllButtons]")

    def test_every_control_has_a_word(self):
        text = read("VideoOSD.xml")
        for slot in ("6001", "6002", "6003", "6004", "6006", "6007"):
            self.assertIn("$VAR[Kozie_OSD_Caption_%s]" % slot, text)
        captions = {v.get("name"): [x.text for x in v.findall("value")] for v in parse("Includes_OSD.xml").iter("variable")}
        self.assertIn("Next episode", captions["Kozie_OSD_Caption_6003"])
        self.assertEqual(captions["Kozie_OSD_Caption_6006"], ["Audio"])
        self.assertEqual(captions["Kozie_OSD_Caption_6007"], ["Subtitles"])
        self.assertEqual(captions["Kozie_OSD_Caption_6001"], ["Play", "Pause"])

    def test_navigation_skips_hidden_slots(self):
        left = [c for c in self.osd.iter("control") if c.get("id") == "6091"][0]
        self.assertEqual(left.find("include").text, "Kozie_OSD_LeftGroup_Navigation")
        self.assertIsNone(left.find("onleft"))
        nav = include_def("Kozie_OSD_LeftGroup_Navigation")
        self.assertIn("6007", [o.text for o in nav.findall("onleft")])
        self.assertIn("6006", [o.text for o in nav.findall("onright")])

    def test_stream_dialogs_keep_the_same_slots(self):
        group = ET.tostring(include_def("OSD_CustomDialog_GroupList"), encoding="unicode")
        self.assertEqual(group.count("<param name=\"slot_visible\">$EXP[Kozie_OSD_AllButtons]</param>"), 4)
        self.assertIn("Kozie_OSD_LeftGroup_Navigation", group)

    def test_last_word_not_clipped(self):
        self.assertIn("<include>Kozie_OSD_Caption_EndSpace</include>", read("VideoOSD.xml"))
        spacer = include_def("Kozie_OSD_Caption_EndSpace").find("control")
        self.assertEqual(spacer.get("id"), "6199")  # an id, so Left/Right can pass through it

    def test_ok_on_audio_and_subtitles_opens_the_list(self):
        self.assertIn("$VAR[Kozie_OSD_Audio_OnClick]", read("Custom_1146_OSD_AudioStreams.xml"))
        self.assertIn("$VAR[Kozie_OSD_Subtitles_OnClick]", read("Custom_1147_OSD_SubtitleStreams.xml"))


class UpNextTests(unittest.TestCase):
    def popup(self, name):
        root = parse(name)
        default = root.find("defaultcontrol")
        return root, default

    def test_upnext_focus_on_play_next_with_countdown(self):
        root, default = self.popup("script-upnext-upnext.xml")
        self.assertEqual((default.text, default.get("always")), ("3012", "true"))
        params = {p.get("name"): p.text for p in root.find("controls/include").findall("param")}
        self.assertEqual(params["primary_label"], "Play next")
        self.assertIn("Window.Property(remaining)", params["heading"])
        self.assertIn("Window.Property(remaining_time)", params["heading_long"])

    def test_stillwatching_keep_watching(self):
        root, default = self.popup("script-upnext-stillwatching.xml")
        self.assertEqual(default.text, "3012")
        params = {p.get("name"): p.text for p in root.find("controls/include").findall("param")}
        self.assertEqual(params["primary_label"], "Keep watching")

    def test_popup_has_upnext_controls(self):
        popup = ET.tostring(include_def("Kozie_UpNext_Popup"), encoding="unicode")
        self.assertIn('id="3014"', popup)  # countdown bar
        self.assertIn("<param name=\"id\">3012</param>", popup)
        self.assertIn("<param name=\"id\">3013</param>", popup)
        # 3013 must be a real button: Up Next calls setLabel on it
        self.assertIn("<control type=\"button\" id=\"$PARAM[id]\">", ET.tostring(include_def("Kozie_Popup_Pill"), encoding="unicode"))

    def test_skip_buttons(self):
        for name, control in (("script-upnext-skip.xml", "3010"), ("script-plex-skip_marker.xml", "3002"),
                              ("script-jellyfin-skip.xml", "3012")):
            with self.subTest(name=name):
                root, default = self.popup(name)
                self.assertEqual(default.text, control)
                self.assertEqual(root.find("controls/include").get("content"), "Kozie_Skip_Popup")


if __name__ == "__main__":
    unittest.main()


class UpNextForkTests(unittest.TestCase):
    """Kozie's Up Next screens must also serve the MoojMidge fork (TMDb Helper playback)."""

    def test_simple_mode_files_match(self):
        for n in ("upnext", "stillwatching"):
            a = open(os.path.join(XML, "script-upnext-%s.xml" % n), encoding="utf-8").read()
            b = open(os.path.join(XML, "script-upnext-%s-simple.xml" % n), encoding="utf-8").read()
            self.assertEqual(a, b)

    def test_close_label_and_countdown_fallbacks(self):
        osd = open(os.path.join(XML, "Includes_OSD.xml"), encoding="utf-8").read()
        self.assertIn('<variable name="Kozie_UpNext_CloseLabel">', osd)
        self.assertIn("Window.Property(stop_close_label)", osd)
        self.assertIn("String.IsEmpty(Window.Property(remaining_time))", osd)


class ShowUpNextTests(unittest.TestCase):
    """Dec 3: a show's page has an Up next row above the seasons; the first button jumps there."""

    def test_up_next_row_and_path(self):
        txt = open(os.path.join(XML, "Includes_DialogInfo.xml"), encoding="utf-8").read()
        self.assertIn("info=trakt_upnext&amp;nextpage=false&amp;tmdb_type=tv&amp;tmdb_id=", txt)
        self.assertIn("System.AddonIsEnabled(script.module.tmdbhelper.sync.trakt)", txt)
        self.assertLess(txt.index("<param name=\"label\">Up next</param>"), txt.index("<param name=\"categoryid\">5018</param>"))
        click = [o.text for o in include_def("Kozie_Info_Primary_OnClick").findall("onclick")]
        self.assertEqual(click[:2], ["SetFocus(5017,0,absolute)", "SetFocus(5018)"])
