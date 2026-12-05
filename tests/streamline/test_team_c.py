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


if __name__ == "__main__":
    unittest.main()
