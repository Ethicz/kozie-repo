"""Kozie Fuse: the built skin (addons/skin.kozie.fuse) and the helper's skin checks.

The skin is built by tools/fuse/make_fuse.py; these tests read what it built."""
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FUSE = os.path.join(ROOT, "addons", "skin.kozie.fuse")
KOZIE = os.path.join(ROOT, "addons", "skin.streamline")
sys.path.insert(0, os.path.dirname(__file__))


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


@unittest.skipUnless(os.path.isdir(FUSE), "Kozie Fuse not built")
class BuiltSkin(unittest.TestCase):
    def test_every_window_and_include_file_parses(self):
        for name in os.listdir(os.path.join(FUSE, "1080i")):
            if name.endswith(".xml"):
                ET.parse(os.path.join(FUSE, "1080i", name))   # raises on a broken file

    def test_kozie_screens_are_kozies(self):
        """Home, the title page, the rail and Kozie's own pop-ups come straight from Kozie."""
        for name in ("Home.xml", "DialogVideoInfo.xml", "DialogSelect.xml", "Custom_1104_MyList.xml"):
            self.assertIn("Kozie", read(FUSE, "1080i", name), name)

    def test_player_screens_are_fuses(self):
        for name in ("VideoOSD.xml", "VideoFullScreen.xml", "DialogSubtitles.xml", "DialogSettings.xml"):
            self.assertNotEqual(read(FUSE, "1080i", name), read(KOZIE, "1080i", name), name)

    def test_no_global_control_defaults(self):
        """Arctic Fuse 3's control defaults would restyle Kozie's screens: none are left."""
        for name in os.listdir(os.path.join(FUSE, "1080i")):
            if name.endswith(".xml"):
                self.assertNotIn("<default type=", read(FUSE, "1080i", name), name)

    def test_kozie_text_numbers_moved(self):
        po = read(FUSE, "language", "resource.language.en_gb", "strings.po")
        ids = [int(x) for x in re.findall(r'msgctxt "#(\d+)"', po)]
        self.assertEqual(len(ids), len(set(ids)), "a text number is used twice")
        self.assertTrue(all(31000 <= i <= 32999 for i in ids))
        kozie_home = read(KOZIE, "1080i", "Home.xml")
        fuse_home = read(FUSE, "1080i", "Home.xml")
        for n in re.findall(r"\$LOCALIZE\[(31\d\d\d)\]", kozie_home):
            self.assertIn("$LOCALIZE[%d]" % (int(n) + 1000), fuse_home)

    def test_includes_list_names_existing_files(self):
        inc = read(FUSE, "1080i", "Includes.xml")
        for name in re.findall(r'<include file="([^"]+)"', inc):
            self.assertTrue(os.path.isfile(os.path.join(FUSE, "1080i", name)), name)
        self.assertIn("Kozie_Includes_Rail.xml", inc)

    def test_licence_and_credit(self):
        addon = read(FUSE, "addon.xml")
        self.assertIn('id="skin.kozie.fuse"', addon)
        self.assertIn("CC BY-NC-SA 4.0", addon)
        self.assertIn("jurialmunkey", addon)
        self.assertIn("jurialmunkey", read(FUSE, "LICENSE.txt"))

    def test_release_is_kozie(self):
        rel = os.path.join(ROOT, "dist", "skin.streamline")
        addon = read(rel, "addon.xml")
        self.assertIn('id="skin.streamline" name="Kozie"', addon)
        self.assertTrue(os.path.isfile(os.path.join(rel, "1080i", "Kozie_FusePlayer.xml")))
        self.assertFalse(os.path.exists(os.path.join(rel, "media", "Textures.xbt")))

    def test_player_in_kozie_style(self):
        """Kozie 2.7.1: Kozie's header, red bar, rounded buttons and Inter Display in the player."""
        d = os.path.join(ROOT, "dist", "skin.streamline", "1080i")
        self.assertIn("KozieFuse.Player.Header", read(d, "DialogSeekBar.xml"))
        self.assertIn("$VAR[ColorWatchedProgress]", read(d, "Includes_OSD.xml"))
        self.assertIn("<value>ffe62e42</value>", read(d, "Includes_Colors.xml"))   # its default: Kozie red
        self.assertIn("kozie/panel.png", read(d, "Includes_Defaults.xml"))
        self.assertIn("InterDisplay-Regular.ttf", read(d, "Includes_Font.xml"))
        self.assertIn("Kozie_FusePlayerLook.xml", read(d, "Includes.xml"))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "dist", "skin.streamline", "extras", "icons", "kozie-cc.png")))
        # One glass panel round each player panel (2.7.4), split at y 592 while a slider is open
        self.assertIn("fuse-glass-bottom.png", read(d, "DialogSlider.xml"))
        self.assertIn("fuse-glass-top.png", read(d, "Dialog_DialogSettings.xml"))
        self.assertEqual(read(d, "Includes_OSD.xml").count("kozie/panel.png"), 5)
        self.assertEqual(read(d, "Includes_OSD.xml").count("kozie/fuse-glass-top.png"), 5)
        for name in ("fuse-glass-top.png", "fuse-glass-bottom.png"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "dist", "skin.streamline", "media", "kozie", name)))

    def test_original_kozie_untouched(self):
        """The build copies Kozie; it never changes addons/skin.streamline."""
        self.assertFalse(os.path.exists(os.path.join(KOZIE, "1080i", "Kozie_Includes_Rail.xml")))
        self.assertNotIn("FuseDefaults_", read(KOZIE, "1080i", "VideoOSD.xml"))


class HelperSkinChecks(unittest.TestCase):
    def setUp(self):
        import kodistubs
        if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
            kodistubs.install()
        sys.path.insert(0, os.path.join(ROOT, "addons", "script.streamline.helper"))
        from resources.lib import kodi
        self.kodi = kodi
        self.xbmc = kodi.xbmc
        self._old = getattr(self.xbmc, "getSkinDir", None)

    def tearDown(self):
        if self._old is not None:
            self.xbmc.getSkinDir = self._old
        if hasattr(self, "_old_exists"):
            import xbmcvfs
            xbmcvfs.exists = self._old_exists

    def use(self, skin, fuse_player=None):
        self.xbmc.getSkinDir = lambda: skin
        if fuse_player is None:
            fuse_player = skin == "skin.kozie.fuse"
        import xbmcvfs
        self._old_exists = getattr(self, "_old_exists", xbmcvfs.exists)
        xbmcvfs.exists = lambda p: fuse_player if p.endswith("Kozie_FusePlayer.xml") else self._old_exists(p)

    def test_kozie_runs_its_own_player(self):
        self.use("skin.streamline")
        self.assertTrue(self.kodi.on_kozie())
        self.assertTrue(self.kodi.kozie_player())

    def test_fuse_is_kozie_without_its_player(self):
        self.use("skin.kozie.fuse")
        self.assertTrue(self.kodi.on_kozie())
        self.assertFalse(self.kodi.kozie_player())
        self.assertEqual(self.kodi.skin_id(), "skin.kozie.fuse")

    def test_kozie_27_has_fuses_player(self):
        """Kozie 2.7 is published as skin.streamline with Fuse's player: Kozie's player work stays off."""
        self.use("skin.streamline", fuse_player=True)
        self.assertTrue(self.kodi.on_kozie())
        self.assertFalse(self.kodi.kozie_player())
        self.assertTrue(self.kodi.on_fuse())

    def test_other_skin(self):
        self.use("skin.estuary")
        self.assertFalse(self.kodi.on_kozie())
        self.assertFalse(self.kodi.kozie_player())
        self.assertEqual(self.kodi.skin_id(), "skin.streamline")


if __name__ == "__main__":
    unittest.main()


class PlayerColors(unittest.TestCase):
    """Kozie Settings' player colors (Kozie 2.7.3)."""

    def setUp(self):
        import kodistubs
        if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
            kodistubs.install()
        sys.path.insert(0, os.path.join(ROOT, "addons", "script.streamline.helper"))
        from resources.lib import playercolors, kodi
        self.pc, self.kodi = playercolors, kodi
        self.strings, self.bools = {}, {}
        self._saved = (kodi.set_skin_string, kodi.set_skin_bool)
        kodi.set_skin_string = lambda n, v, force=False: self.strings.__setitem__(n, v)
        kodi.set_skin_bool = lambda n, v: self.bools.__setitem__(n, v)

    def tearDown(self):
        self.kodi.set_skin_string, self.kodi.set_skin_bool = self._saved

    @staticmethod
    def contrast(a, b):
        def lum(h):
            c = [int(h[i:i + 2], 16) / 255 for i in (2, 4, 6)]
            c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        hi, lo = sorted([lum(a), lum(b)], reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    def test_text_reads_on_every_highlight(self):
        for key, color, white in self.pc.HIGHLIGHTS:
            text = "ffffffff" if white else "ff272727"   # Fuse's two selected-text colors
            self.assertGreaterEqual(self.contrast(color, text), 4.3, key)

    def test_default_clears_the_string(self):
        self.pc.set_highlight(0)
        self.assertEqual(self.strings[self.pc.HIGHLIGHT], "")
        self.assertFalse(self.bools[self.pc.WHITE_TEXT])
        self.pc.set_progress(0)
        self.assertEqual(self.strings[self.pc.PROGRESS], "")

    def test_choice_sets_color_and_text(self):
        red = [k for k, *_ in self.pc.HIGHLIGHTS].index("color_red")
        self.pc.set_highlight(red)
        self.assertEqual(self.strings[self.pc.HIGHLIGHT], "ffe62e42")
        self.assertTrue(self.bools[self.pc.WHITE_TEXT])
        blue = [k for k, _ in self.pc.PROGRESS_COLORS].index("color_blue")
        self.pc.set_progress(blue)
        self.assertEqual(self.strings[self.pc.PROGRESS], "ff2563eb")

    def test_progress_default_matches_skin(self):
        """The first progress choice is the skin's own default, so clearing it gives that color."""
        self.assertEqual(self.pc.PROGRESS_COLORS[0][1], "ffe62e42")
        self.assertEqual(self.pc.HIGHLIGHTS[0][1], "ffffffff")
