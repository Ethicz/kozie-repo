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


if __name__ == "__main__":
    unittest.main()


