# -*- coding: utf-8 -*-
"""Kozie 1.2 Team A (navigation and touch): side menu, Back rules, hold Back, tap targets, focus memory."""
import json
import os
import re
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SKIN = os.path.join(ROOT, "addons", "skin.streamline")
HELPER = os.path.join(ROOT, "addons", "script.streamline.helper")
XML = os.path.join(SKIN, "1080i")
KEYMAP = os.path.join(HELPER, "resources", "keymaps", "streamline_touch.xml")

OWNED = ["Includes_Home.xml", "Home.xml", "Custom_1181_Dialog_Submenu.xml",
         "Custom_1182_Dialog_Topmenu_Overlay.xml", "Includes_Actions.xml"]


def _root(name):
    return ET.parse(os.path.join(XML, name)).getroot()


def _include(root, name):
    for inc in root.iter("include"):
        if inc.get("name") == name:
            return inc
    raise AssertionError("include %s missing" % name)


def _named(root, tag, name):
    for el in root.iter(tag):
        if el.get("name") == name:
            return el
    raise AssertionError("%s %s missing" % (tag, name))


def _text(el):
    return ET.tostring(el, encoding="unicode")


VERTICAL = "Skin.HasSetting(HomeSwitcher.Vertical)"


class HoldBackTests(unittest.TestCase):
    """A4: hold Back = Home everywhere, normal Back and hold OK untouched."""

    def setUp(self):
        self.km = ET.parse(KEYMAP).getroot()

    def _keys(self, section):
        out = []
        for sec in self.km:
            if sec.tag.lower() == section:
                for kb in sec.findall("keyboard"):
                    out += [(k.tag, k.get("mod"), (k.text or "").strip()) for k in kb]
        return out

    def test_global_and_home(self):
        g = [a for t, m, a in self._keys("global") if (t, m) == ("backspace", "longpress")]
        self.assertEqual(len(g), 1)
        self.assertIn("Dialog.Close(all,true)||ActivateWindow(Home)", g[0])  # works over dialogs too
        self.assertIn(("backspace", "longpress", "ActivateWindow(Home)"), self._keys("home"))
        home = [s for s in self.km if s.tag.lower() == "home"][0]
        self.assertIsNone(home.find("touch"))  # sideways swipes still scroll Home's rows

    def test_info_page_closes_dialog_first(self):
        keys = self._keys("movieinformation")
        self.assertEqual(len(keys), 1)
        tag, mod, action = keys[0]
        self.assertEqual((tag, mod), ("backspace", "longpress"))
        self.assertIn("Dialog.Close(all,true)||ActivateWindow(Home)", action)
        self.assertTrue(action.startswith("RunScript(script.skinvariables,"))

    def test_nothing_else_on_the_remote_changes(self):
        for sec in self.km:
            name = sec.tag.lower()
            for kb in sec.findall("keyboard"):
                for k in kb:
                    if name == "fullscreenvideo":
                        continue
                    self.assertEqual(k.tag, "backspace", ET.tostring(k))  # never return/enter (hold OK = voice, menu)
                    self.assertEqual(k.get("mod"), "longpress", ET.tostring(k))  # short Back stays Back
            if name != "fullscreenvideo":
                self.assertFalse(sec.findall("remote") + sec.findall("joystick") + sec.findall("gamepad"))
        names = {s.tag.lower() for s in self.km if s.find("keyboard") is not None}
        self.assertEqual(names, {"global", "home", "movieinformation", "fullscreenvideo", "videoosd"})

    def test_back_in_video_stops_but_osd_back_only_hides(self):
        fs = [s for s in self.km if s.tag.lower() == "fullscreenvideo"]
        self.assertEqual(len(fs), 1)
        keys = {(k.tag, k.get("mod")): k.text for k in fs[0].find("keyboard")}
        self.assertEqual(keys, {("backspace", None): "Stop", ("backspace", "longpress"): "Stop",
                                ("browser_back", None): "Stop", ("escape", None): "Stop"})
        self.assertEqual(fs[0].find("remote/back").text, "Stop")
        self.assertIsNone(fs[0].find("keyboard/return"))  # OK still opens the controls
        osd = [s for s in self.km if s.tag.lower() == "videoosd"]
        for sec in osd:
            kb = [(k.tag, k.get("mod"), k.text) for k in sec.findall("keyboard/*")]
            self.assertEqual(kb, [("backspace", "longpress", "Stop")])  # short Back still only hides the controls
            self.assertIsNone(sec.find("remote"))

if __name__ == "__main__":
    unittest.main()
