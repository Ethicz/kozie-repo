"""2.5 pictures: Reduce motion also switches Kodi's slideshow pan and zoom, and the pictures,
programs and favorites windows are built from Kozie's tile grid."""
import os
import sys
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline", "1080i")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
sys.path.insert(0, HERE)
sys.path.insert(0, HELPER)

import kodistubs  # noqa: E402

if "xbmcaddon" not in sys.modules or not hasattr(sys.modules["xbmcaddon"], "Addon"):
    kodistubs.install()

from resources.lib import appearance  # noqa: E402


class SlideshowMotion(unittest.TestCase):
    def _set(self, on):
        with mock.patch.object(appearance.xbmc, "getSkinDir", return_value=appearance.SKIN), \
                mock.patch.object(appearance.kodi, "set_skin_bool"), \
                mock.patch.object(appearance, "put", return_value=True) as put:
            self.assertTrue(appearance.set_reduce_motion(on))
        return put

    def test_reduce_motion_on_turns_slideshow_effects_off(self):
        self._set(True).assert_called_once_with("slideshow.displayeffects", False)

    def test_reduce_motion_off_turns_them_back_on(self):
        self._set(False).assert_called_once_with("slideshow.displayeffects", True)


class Windows(unittest.TestCase):
    def _includes(self, name):
        root = ET.parse(os.path.join(SKIN, name)).getroot()
        return [i.text or i.get("content") for i in root.iter("include")]

    def test_tile_grid_windows(self):
        for name, tile in (("MyPics.xml", "Kozie.Photo.Tile"), ("MyPrograms.xml", "Kozie.App.Tile"),
                           ("MyFavourites.xml", "Kozie.App.Tile")):
            root = ET.parse(os.path.join(SKIN, name)).getroot()
            inc = next(i for i in root.iter("include") if i.get("content") == "Kozie.Tile.Grid")
            params = {p.get("name"): p.get("value") for p in inc.findall("param")}
            self.assertEqual(params["tile"], tile, name)

    def test_slideshow_button_is_kodis(self):
        root = ET.parse(os.path.join(SKIN, "MyPics.xml")).getroot()
        self.assertTrue(any(c.get("id") == "6" and c.get("type") == "button" for c in root.iter("control")))

    def test_picture_info_list_is_5(self):
        root = ET.parse(os.path.join(SKIN, "DialogPictureInfo.xml")).getroot()
        self.assertTrue(any(c.get("id") == "5" and c.get("type") == "list" for c in root.iter("control")))


if __name__ == "__main__":
    unittest.main()
