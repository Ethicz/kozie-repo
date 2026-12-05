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


if __name__ == "__main__":
    unittest.main()


