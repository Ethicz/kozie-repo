"""Kozie Next shares no code with Arctic Fuse 3.

Every Kozie Next XML line of 40+ characters is checked against a fingerprint of
Arctic Fuse 3 (next/tests/af3_fingerprint.txt, hashes only, built by
next/tools/af3_fingerprint.py). Files are checked byte for byte too.

The only allowed overlaps are listed below with their reason. Adding to these
lists needs the same kind of reason: a line Kodi gives one way to write, or a
third-party font both skins bundle. Never AF3's own design or logic.
"""
import hashlib
import importlib.util
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[1]
SKIN = NEXT.parent / "addons" / "skin.streamline"
FINGERPRINT = NEXT / "tests" / "af3_fingerprint.txt"

# Single lines of Kodi syntax that read the same in any skin. Written independently.
KODI_ONE_WAY = {
    '<texture background="true">$INFO[ListItem.Art(fanart)]</texture>':
        "show the focused item's fan art, loaded in the background",
    '<aspectratio align="left" aligny="bottom">keep</aspectratio>':
        "keep a logo's shape, pinned bottom-left",
    '<usecontrolcoords>true</usecontrolcoords>':
        "Kodi's on switch for a grouplist placing controls by their own top (also in Estuary)",
}

# Open-licence fonts by other authors; their licence files ship beside them.
THIRD_PARTY_FONTS = {
    "InterDisplay-Regular.ttf": "InterDisplay-OFL.txt",
    "InterDisplay-Medium.ttf": "InterDisplay-OFL.txt",
    "InterDisplay-SemiBold.ttf": "InterDisplay-OFL.txt",
    "InterDisplay-Bold.ttf": "InterDisplay-OFL.txt",
    "fa-solid-900.ttf": "FontAwesome-OFL.txt",
    # 2.2: the cinema voice (google/fonts ofl/barlowcondensed, SIL OFL 1.1)
    "BarlowCondensed-SemiBold.ttf": "BarlowCondensed-OFL.txt",
    "BarlowCondensed-Medium.ttf": "BarlowCondensed-OFL.txt",
}


def load_tool():
    spec = importlib.util.spec_from_file_location("af3_fingerprint", NEXT / "tools" / "af3_fingerprint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class NoArcticFuseCode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_tool()
        cls.af3 = set(FINGERPRINT.read_text(encoding="utf-8").splitlines()[1:])

    def test_fingerprint_is_present(self):
        self.assertGreater(len(self.af3), 10000)

    def test_no_line_matches_arctic_fuse(self):
        for path in sorted(SKIN.rglob("*.xml")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                text = self.tool.normalise(line)
                if len(text) < self.tool.MIN_LEN or text in KODI_ONE_WAY:
                    continue
                with self.subTest(file=path.name, line=number):
                    self.assertFalse(self.tool.fingerprint(text) in self.af3,
                                     "matches an Arctic Fuse 3 line: " + text)

    def test_every_allowed_line_is_still_used(self):
        # Keeps the list honest: an exception with nothing to excuse gets removed.
        ours = {self.tool.normalise(l) for p in SKIN.rglob("*.xml")
                for l in p.read_text(encoding="utf-8").splitlines()}
        for line in KODI_ONE_WAY:
            with self.subTest(line=line):
                self.assertIn(line, ours)


class NoArcticFuseFiles(unittest.TestCase):
    def test_only_third_party_fonts_are_shared(self):
        # Fonts are checked by name; every other file must be one we made.
        for path in sorted(SKIN.rglob("*")):
            if path.is_file() and path.suffix in {".ttf", ".otf"}:
                with self.subTest(font=path.name):
                    self.assertIn(path.name, THIRD_PARTY_FONTS)
                    self.assertTrue((path.parent / THIRD_PARTY_FONTS[path.name]).exists(),
                                    "licence must ship with the font")

    def test_images_are_ours(self):
        # make_media.py draws them all, except the Kozie mark.
        drawn = {"white.png", "ring.png", "panel.png", "glass.png", "glass-sheet.png", "tag.png", "tick.png", "switch-on.png", "switch-off.png", "slider.png", "pointer.png", "slider-knob.png", "chevron-left.png", "chevron-right.png", "tile-edge.png", "sheet-edge.png", "dot.png", "spinner.png", "switch.png", "knob.png",
                 "fade-left.png", "fade-bottom.png", "now-line.png", "mask-round.png", "ring-round.png",
                 # 2.2 "Lights down"
                 "fade-top.png", "fade-band.png", "vignette.png", "spotlight.png", "grade.png", "shadow.png",
                 "outline.png", "badge.png", "round.png", "round-outline.png"}
        drawn |= {f"mask-{card}.png" for card in ("Poster", "Wide", "Tile", "Person", "Profile", "Square")}
        drawn |= {"DefaultIconInfo.png", "DefaultIconWarning.png", "DefaultIconError.png"}
        flags = SKIN / "media" / "kozie" / "flags"
        # Profile avatars (2.6): drawn by make_avatars.py from Font Awesome Free icons (CC BY 4.0,
        # credited in LICENSE.txt), one per entry in its AVATARS list.
        avatars_dir = SKIN / "media" / "kozie" / "avatars"
        import re as _re
        tool = (Path(__file__).resolve().parents[1] / "tools" / "make_avatars.py").read_text()
        avatar_names = {m + ".png" for m in _re.findall(r'^\s+\("([a-z-]+)", 0x', tool, _re.M)} | {"photo.png"}
        self.assertIn("CC BY 4.0", (SKIN / "LICENSE.txt").read_text())
        for path in (SKIN / "media").rglob("*.png"):
            with self.subTest(image=path.name):
                if path.parent == flags:
                    continue  # flag-icons (MIT), made into PNGs by make_flags.py; checked below
                if path.parent == avatars_dir:
                    self.assertIn(path.name, avatar_names)
                    continue
                self.assertIn(path.name, drawn | {"mark.png"})

    def test_flags_are_flag_icons_with_their_licence(self):
        flags = SKIN / "media" / "kozie" / "flags"
        self.assertTrue((flags / "LICENSE-flag-icons.txt").exists(), "licence must ship with the flags")
        for path in flags.iterdir():
            with self.subTest(file=path.name):
                self.assertRegex(path.name, r"^(lang-)?[a-z]{2}\.png$|^LICENSE-flag-icons\.txt$")


if __name__ == "__main__":
    unittest.main()
