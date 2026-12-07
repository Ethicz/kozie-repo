# -*- coding: utf-8 -*-
"""Player colors (Kozie 2.7.3): what is highlighted in the player, and its progress bar.

Kozie's player comes from Arctic Fuse 3, which reads these from two skin strings:
focuscolor.name (the highlight) and watchedprogresscolor.name (the bar). Text on the highlight
is dark unless the skin setting RevertSelectedText is on, so each highlight color carries the
text color that reads on it (4.5:1 or better; Kozie red with white is 4.3:1, fine for the
player's large text). Kozie's own screens keep Kozie's white focus.
Only shown when the player is Fuse's (kodi.fuse_player)."""
import xbmc

from . import kodi
from .text import t

HIGHLIGHT = "focuscolor.name"
PROGRESS = "watchedprogresscolor.name"
WHITE_TEXT = "RevertSelectedText"

# (name key, color, white text on it). The first of each list is the default: the skin's own
# value when the string is empty, so choosing it clears the string.
HIGHLIGHTS = (
    ("color_white", "ffffffff", False),
    ("color_red", "ffe62e42", True),
    ("color_blue", "ff2563eb", True),
    ("color_green", "ff15803d", True),
    ("color_purple", "ff7c3aed", True),
    ("color_pink", "ffdb2777", True),
    ("color_gold", "fff2c14e", False),
    ("color_teal", "ff2bbfb3", False),
)
PROGRESS_COLORS = (
    ("color_red", "ffe62e42"),
    ("color_white", "ffffffff"),
    ("color_blue", "ff2563eb"),
    ("color_green", "ff15803d"),
    ("color_purple", "ff7c3aed"),
    ("color_pink", "ffdb2777"),
    ("color_gold", "fff2c14e"),
    ("color_teal", "ff2bbfb3"),
)


def _index(name, colors):
    value = (xbmc.getInfoLabel("Skin.String(%s)" % name) or "").strip().lower()
    for i, entry in enumerate(colors):
        if entry[1] == value:
            return i
    return 0 if not value else -1


def _label(index, colors, name):
    if index < 0:   # set some other way (Arctic Fuse 3's own picker): show the code
        return xbmc.getInfoLabel("Skin.String(%s)" % name)
    return t(colors[index][0])


def highlight_label():
    return _label(_index(HIGHLIGHT, HIGHLIGHTS), HIGHLIGHTS, HIGHLIGHT)


def progress_label():
    return _label(_index(PROGRESS, PROGRESS_COLORS), PROGRESS_COLORS, PROGRESS)


def _choices(colors):
    # A dot in the color itself, then its name.
    return ["[COLOR %s]●[/COLOR]  %s" % (c[1], t(c[0])) for c in colors]


def set_highlight(index):
    key, color, white_text = HIGHLIGHTS[index]
    kodi.set_skin_string(HIGHLIGHT, "" if index == 0 else color)
    kodi.set_skin_bool(WHITE_TEXT, white_text)


def set_progress(index):
    kodi.set_skin_string(PROGRESS, "" if index == 0 else PROGRESS_COLORS[index][1])


def choose_highlight():
    import xbmcgui
    i = xbmcgui.Dialog().select(t("player_highlight"), _choices(HIGHLIGHTS),
                                preselect=max(_index(HIGHLIGHT, HIGHLIGHTS), 0))
    if i >= 0:
        set_highlight(i)


def choose_progress():
    import xbmcgui
    i = xbmcgui.Dialog().select(t("player_progress"), _choices(PROGRESS_COLORS),
                                preselect=max(_index(PROGRESS, PROGRESS_COLORS), 0))
    if i >= 0:
        set_progress(i)
