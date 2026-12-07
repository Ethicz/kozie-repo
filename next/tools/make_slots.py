#!/usr/bin/env python3
"""Write 1080i/Includes_Slots.xml: the rows of Home, Movies, TV Shows and My List as Kozie Helper sets them.

Kozie Helper (homerows.py) keeps each page's rows in its row files and publishes them as skin
strings, per page and row number n (1 to SLOTS):
    Kozie.<Page>.<n>.Label            the heading
    Kozie.<Page>.<n>.Poster/.Wide/.Tile  the TMDb Helper address, in the one string for the
                                      row's card shape (the other two stay empty)
    Kozie.<Page>.<n>.Plays            "true" when OK should play (Continue Watching)
Each row number gets three Kozie.Rows, one per card shape. A list loads its address even while
hidden, so each takes its address from a variable that is empty unless that shape is the one in
use: only one list per row ever asks TMDb Helper anything. Kodi variables can't take parameters,
hence one per page, row and shape, written out here rather than by hand.

    python3 next/tools/make_slots.py      (a test checks the file is up to date)
"""
from pathlib import Path

SLOTS = 12
PAGES = ("Home", "Movies", "TV", "MyList")
SHAPES = ("Poster", "Wide", "Tile")
FIRST_ID = 5101
OUT = Path(__file__).resolve().parents[2] / "addons" / "skin.streamline" / "1080i" / "Includes_Slots.xml"
# reload: each row's own, which Kozie Helper moves along with TMDb Helper's reload signal only for
# rows that change when something is watched (homerows.personal: Continue Watching, My List...).
# Trending, Popular and the rest keep what they loaded, so pages don't fetch every row again
# after each video (each fetch starts Python, slow on Android boxes).
TAIL = ("&amp;widget=true&amp;reload=$INFO[Window(Home).Property(Kozie.Reload.%s.%d)]"
        "$INFO[Window(Home).Property(Kozie.Rows.Retry),&amp;retry=]")


def variable(page, n, shape):
    key = "Kozie.%s.%d.%s" % (page, n, shape)
    # Live TV's "On now" row (2.5) is a Kodi address, not TMDb Helper's: it takes no widget/reload
    # tail (Kodi reads the tail as part of the channel group's name). Only wide rows carry it.
    live = ('        <value condition="String.StartsWith(Skin.String(%s),pvr://)">$INFO[Skin.String(%s)]</value>\n'
            % (key, key)) if shape == "Wide" else ""
    return ('    <variable name="Kozie.Slot.%s.%d.%s">\n%s'
            '        <value condition="!String.IsEmpty(Skin.String(%s))">$INFO[Skin.String(%s)]%s</value>\n'
            '    </variable>\n' % (page, n, shape, live, key, key, TAIL % (page, n)))


def slots(page):
    out = ['    <include name="Kozie.Slots.%s">\n' % page]
    for n in range(1, SLOTS + 1):
        ids = [FIRST_ID + (n - 1) * len(SHAPES) + k for k in range(len(SHAPES))]
        out.append('        <include content="Kozie.Slot">\n'
                   '            <param name="page" value="%s"/>\n'
                   '            <param name="n" value="%d"/>\n'
                   '            <param name="poster" value="%d"/>\n'
                   '            <param name="wide" value="%d"/>\n'
                   '            <param name="tile" value="%d"/>\n'
                   '        </include>\n' % (page, n, *ids))
    out.append("    </include>\n")
    return "".join(out)


def text():
    parts = ['<?xml version="1.0" encoding="UTF-8"?>\n',
             "<!-- Written by next/tools/make_slots.py; don't edit by hand. See that file. -->\n",
             "<includes>\n"]
    for page in PAGES:
        parts.append(slots(page))
    for page in PAGES:
        for n in range(1, SLOTS + 1):
            for shape in SHAPES:
                parts.append(variable(page, n, shape))
    parts.append("</includes>\n")
    return "".join(parts)


if __name__ == "__main__":
    OUT.write_text(text(), encoding="utf-8")
    print("wrote", OUT)
