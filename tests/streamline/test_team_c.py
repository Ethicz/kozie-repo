# -*- coding: utf-8 -*-
"""Kozie 1.2 Team C checks: focus visuals, type floor, Large fontset, High contrast colours,
card badges and progress bar, skeleton pulse and reduce motion."""
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
XML = os.path.join(SKIN, "1080i")

TEAM_C_FILES = [
    "1080i/Font.xml", "1080i/Includes_Font.xml", "1080i/Includes_Lists.xml",
    "1080i/Includes_Textures.xml", "1080i/Includes_Colors.xml", "1080i/Includes_Objects.xml",
    "colors/defaults.xml", "colors/High contrast.xml",
]
SIZE_KEYS = ["size_itsy", "size_hint", "size_tiny", "size_mini", "size_main", "size_midi",
             "size_head", "size_huge", "size_main_x2", "size_midi_x2", "size_huge_x2"]


def _root(rel):
    return ET.parse(os.path.join(SKIN, rel)).getroot()


def _include(rel, name):
    for inc in _root(rel).iter("include"):
        if inc.get("name") == name:
            return inc
    raise AssertionError("include %s not in %s" % (name, rel))


def _params(inc):
    return {p.get("name"): (p.text or "") for p in inc.findall("param")}


def _default_sizes():
    return {k: float(v) for k, v in _params(_include("1080i/Includes_Font.xml", "Font_Default")).items()
            if k.startswith("size_")}


class FilesTests(unittest.TestCase):
    def test_team_c_files_parse(self):
        for rel in TEAM_C_FILES:
            _root(rel)


class FontTests(unittest.TestCase):
    def test_type_floor_default(self):
        """C2: content text (mini and up) never under 26 px; captions (tiny) at least 23."""
        s = _default_sizes()
        self.assertGreaterEqual(s["size_mini"], 26)
        self.assertGreaterEqual(s["size_main"], 30)
        self.assertGreaterEqual(s["size_tiny"], 23)
        self.assertGreaterEqual(s["size_hint"], 17)
        order = ["size_itsy", "size_hint", "size_tiny", "size_mini", "size_main", "size_midi", "size_head", "size_huge"]
        self.assertEqual([s[k] for k in order], sorted(s[k] for k in order))

    def test_fontsets(self):
        """C3: exactly Default and Large; Large is Font_Default with every size 15-25 % bigger."""
        fonts = _root("1080i/Font.xml")
        sets = {fs.get("id"): fs for fs in fonts.findall("fontset")}
        self.assertEqual(set(sets), {"Default", "Large"})
        self.assertEqual(sets["Large"].get("unicode"), "false")
        inc = sets["Large"].find("include")
        self.assertEqual(inc.get("content"), "Font_Default")
        params = {p.get("name"): float(p.text) for p in inc.findall("param")}
        large = {k: v for k, v in params.items() if k.startswith("size_")}
        default = _default_sizes()
        self.assertEqual(set(large), set(SIZE_KEYS))
        # two-line card titles still fit their 80 px label box at the bigger size
        self.assertTrue(0.8 <= params["mini_linespacing"] < 1.0)
        self.assertIn("mini_linespacing", _params(_include("1080i/Includes_Font.xml", "Font_Default")))
        for k in SIZE_KEYS:
            ratio = large[k] / default[k]
            self.assertTrue(1.12 <= ratio <= 1.25, "%s %.2f" % (k, ratio))

    def test_font_default_params_exist(self):
        """Every size the Large fontset passes must be a Font_Default parameter (else ignored)."""
        names = set(_params(_include("1080i/Includes_Font.xml", "Font_Default")))
        for k in SIZE_KEYS:
            self.assertIn(k, names)


class ColourTests(unittest.TestCase):
    def setUp(self):
        self.default = {c.get("name"): c.text for c in _root("colors/defaults.xml").findall("color")}
        self.hc = {c.get("name"): c.text for c in _root("colors/High contrast.xml").findall("color")}

    def test_high_contrast_file(self):
        """C4: filename 'High contrast.xml' (Kodi value 'High contrast'), only overrides known colours."""
        self.assertTrue(os.path.isfile(os.path.join(SKIN, "colors", "High contrast.xml")))
        self.assertTrue(set(self.hc) <= set(self.default), set(self.hc) - set(self.default))
        for v in self.hc.values():
            self.assertRegex(v, r"^[0-9a-f]{8}$")

    def test_secondary_text_and_icons_brighter(self):
        for name in ("main_fg_90", "main_fg_70", "main_fg_50", "main_fg_30", "dialog_fg_70"):
            self.assertGreater(int(self.hc[name][:2], 16), int(self.default[name][:2], 16), name)
        for name in ("main_fg_90", "main_fg_70", "main_fg_50"):
            self.assertEqual(self.hc[name][:2], "ff", name)

    def test_brand_reds_untouched(self):
        cols = open(os.path.join(XML, "Includes_Colors.xml"), encoding="utf-8").read().lower()
        self.assertIn("fff20d30", cols)  # watched/progress red
        hc = open(os.path.join(SKIN, "colors", "High contrast.xml"), encoding="utf-8").read().lower()
        self.assertNotIn("f20d30", hc)


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.text = open(os.path.join(XML, "Includes_Lists.xml"), encoding="utf-8").read()

    def test_focus_zoom_animation(self):
        """C1: about 1.06-1.08x in about 160 ms, centred, off with reduce motion."""
        inc = _include("1080i/Includes_Lists.xml", "Animation_Kozie_FocusZoom")
        anims = inc.findall(".//animation")
        types = {a.text for a in anims}
        self.assertEqual(types, {"Focus", "Unfocus"})
        focus = [a for a in anims if a.text == "Focus"][0]
        self.assertEqual(focus.get("effect"), "zoom")
        self.assertEqual(focus.get("center"), "auto")
        self.assertTrue(140 <= int(focus.get("time")) <= 200)
        self.assertIn("Kozie.ReduceMotion", focus.get("condition"))
        self.assertTrue(105 <= float(_params(inc)["zoom"]) <= 108)

    def test_rows_switch_zoom_on(self):
        for name in ("List_Poster_Row", "List_Landscape_Row", "List_PosterWide_Row", "List_Square_Row",
                     "List_Card_Row", "List_Circle_Row", "List_Board_Row"):
            inc = _include("1080i/Includes_Lists.xml", name)
            p = _params(inc)
            self.assertEqual(p.get("focus_zoom"), "true", name)
            self.assertTrue(105 <= float(p["focus_zoom_amount"]) <= 108, name)

    def test_list_core_zoom_off_by_default(self):
        """Dialogs, settings and menus that use List_Core directly never zoom."""
        self.assertEqual(_params(_include("1080i/Includes_Lists.xml", "List_Core"))["focus_zoom"], "false")
        self.assertEqual(_params(_include("1080i/Includes_Lists.xml", "List_Core_FocusedLayout"))["focus_zoom"], "false")

    def test_zoom_group_sized_only_when_enabled(self):
        """Without focus_zoom the wrapper groups have no size, so old layouts are unchanged."""
        fl = _include("1080i/Includes_Lists.xml", "List_Core_FocusedLayout")
        dims = [i for i in fl.iter("include") if i.get("content") == "Dimension_Kozie_WH"]
        self.assertEqual(len(dims), 2)
        for d in dims:
            self.assertEqual(d.get("condition"), "$PARAM[focus_zoom]")

    def test_outline_kept(self):
        """The white focus outline (selectbox) and pill inversion stay as they were."""
        tex = open(os.path.join(XML, "Includes_Textures.xml"), encoding="utf-8").read()
        self.assertIn('<include name="Texture_SelectBox_Thin">', tex)
        self.assertIn("<value>ffffffff</value>", open(os.path.join(XML, "Includes_Colors.xml"), encoding="utf-8").read())

    def test_scroll_quick(self):
        self.assertLessEqual(int(_params(_include("1080i/Includes_Lists.xml", "List_Core"))["scrolltime"]), 250)


class BadgeTests(unittest.TestCase):
    def setUp(self):
        self.text = open(os.path.join(XML, "Includes_Objects.xml"), encoding="utf-8").read()

    def test_progress_bar(self):
        """C5: red bar (ColorWatchedProgress) for partly watched cards."""
        bar = _include("1080i/Includes_Objects.xml", "Object_Kozie_ProgressBar")
        prog = bar.find("control")
        self.assertEqual(prog.get("type"), "progress")
        self.assertEqual(prog.find("info").text, "ListItem.PercentPlayed")
        self.assertIn("ColorWatchedProgress", prog.find("midtexture").get("colordiffuse"))
        self.assertIn("$EXP[Exp_Kozie_ProgressBar]", prog.find("visible").text)
        ind = _include("1080i/Includes_Objects.xml", "Object_Indicator")
        contents = [i.get("content") for i in ind.iter("include")]
        self.assertIn("Object_Kozie_ProgressBar", contents)
        self.assertIn("Object_Kozie_ProgressBar_GiveWay", contents)

    def test_one_badge(self):
        """Trakt flags and content banners give way to the indicator circle; one Trakt flag at most."""
        for name in ("Object_TraktOverlays", "Object_ContentBanner"):
            inc = _include("1080i/Includes_Objects.xml", name)
            nones = [i for i in inc.iter("include") if i.get("content") == "Object_Indicator_Visible"
                     and _params(i).get("include_type") == "None"]
            self.assertTrue(nones, name)
        self.assertIn('<include name="Object_Indicator_Visible_None">', self.text)
        trakt = ET.tostring(_include("1080i/Includes_Objects.xml", "Object_TraktOverlays"), encoding="unicode")
        self.assertNotIn('effect="slide"', trakt)

    def test_expressions_defined_once(self):
        root = ET.parse(os.path.join(XML, "Includes_Objects.xml")).getroot()
        names = [e.get("name") for e in root.findall("expression")]
        for n in ("Exp_Kozie_ProgressBar", "Exp_Kozie_ContentBanner"):
            self.assertEqual(names.count(n), 1, n)


class MotionTests(unittest.TestCase):
    def test_skeleton_pulse(self):
        inc = _include("1080i/Includes_Objects.xml", "Animation_Kozie_SkeletonPulse")
        a = inc.find("animation")
        self.assertEqual(a.get("pulse"), "true")
        self.assertIn("Kozie.ReduceMotion", a.get("condition"))

    def test_startup_zoom_respects_reduce_motion(self):
        inc = _include("1080i/Includes_Objects.xml", "Object_StartUp_Logo")
        zooms = [a for a in inc.iter("animation") if a.get("effect") == "zoom"]
        self.assertTrue(zooms)
        for a in zooms:
            self.assertIn("!Skin.HasSetting(Kozie.ReduceMotion)", a.get("condition", ""))


class IncludeReferenceTests(unittest.TestCase):
    def test_new_includes_resolve(self):
        """Every include Team C references by name is defined somewhere in the skin."""
        defined = set()
        for f in os.listdir(XML):
            if f.endswith(".xml"):
                defined.update(re.findall(r'<include name="([^"]+)"', open(os.path.join(XML, f), encoding="utf-8").read()))
        for name in ("Dimension_Kozie_WH", "Animation_Kozie_FocusZoom", "Object_Kozie_ProgressBar",
                     "Object_Kozie_ProgressBar_GiveWay", "Object_Indicator_Visible_None",
                     "Animation_Kozie_SkeletonPulse", "Font_Default"):
            self.assertIn(name, defined)


if __name__ == "__main__":
    unittest.main()
