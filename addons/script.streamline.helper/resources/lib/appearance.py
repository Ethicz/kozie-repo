# -*- coding: utf-8 -*-
"""How Kozie looks: modern subtitles, Bigger text and High contrast.

Everything goes through Kodi's own settings (JSON-RPC Settings.GetSettingValue/SetSettingValue)
and only these Kodi settings are touched. Subtitles are changed once, and only where a setting
is still at Kodi's default, so nothing Jimmy picked himself is ever changed."""
import os
import re
import shutil

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import kodi

SKIN = "skin.streamline"

# Plain subtitles (Jimmy, 4 Dec 2026, late: "pretty plain looking, no outline"): white, bold, no
# outline, no box; only a faint soft shadow so white words still read over a white scene.
# (Before: a thin outline softened by a blur, 1.2-1.8.)
# (setting id, Kodi 21 default, Kozie value). Ids and defaults: system/settings/settings.xml.
# subtitles.backgroundtype: 0 none, 1 shadow, 2 box, 3 square box. Kozie uses 1: a soft drop shadow, never a box.
SUBTITLES = (
    ("subtitles.fontsize", 42, 30),               # 2.0: 30 ("Medium"); 1.7-1.8 used 44, 1.2-1.6 50
    ("subtitles.style", 0, 1),                    # 1 = bold
    ("subtitles.colorpick", "FFFFFFFF", "FFFFFFFF"),
    ("subtitles.bordersize", 25, 0),             # no outline
    ("subtitles.bordercolorpick", "FF000000", "FF000000"),
    ("subtitles.blur", 0, 0),
    ("subtitles.backgroundtype", 0, 1),          # a faint drop shadow, no box
    ("subtitles.shadowopacity", 100, 40),        # faint: there to keep words readable, not seen
)
FONTNAME = "subtitles.fontname"
FONT_DEFAULT = "DEFAULT"
FONT_FAMILY = "Inter Display"   # Kozie 2's type, shipped with the skin
FONT_FILES = ("InterDisplay-Regular.ttf", "InterDisplay-Bold.ttf", "InterDisplay-OFL.txt")
USER_FONTS = "special://home/media/Fonts/"

# Bigger text and High contrast: the skin's fontset id and colour file name (Kodi drops ".xml").
FONT_SETTING = "lookandfeel.font"
COLORS_SETTING = "lookandfeel.skincolors"
FONT_NORMAL, FONT_LARGE = "Default", "Large"
# Kozie 2: the same styles in Kodi's arial.ttf, for Korean, Japanese and Chinese text.
FONT_ALL = "All languages"
COLORS_NORMAL, COLORS_HIGH = "SKINDEFAULT", "high contrast"   # file names are lower case (2.0.3)


def get(setting):
    try:
        return kodi.jsonrpc("Settings.GetSettingValue", {"setting": setting}).get("value")
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return None


def put(setting, value):
    try:
        return bool(kodi.jsonrpc("Settings.SetSettingValue", {"setting": setting, "value": value}))
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return False


def _same(current, default):
    if isinstance(default, str):
        return str(current or "").upper() == default.upper()
    return current == default


# ---------------------------------------------------------------- subtitles

# Kozie 1.7: subtitle size is a choice (Kozie Settings > Look, and the player's Subtitles list).
# Kodi's own setting subtitles.fontsize (px) is the only thing changed.
SIZE_SETTING = "subtitles.fontsize"
SUBTITLE_SIZES = (("Small", 26), ("Medium", 30), ("Large", 36), ("Extra large", 42))
# Kozie 1.7-2.0.0 sizes (Jimmy, 5 Dec 2026: "too big even on its smallest"), moved over once.
OLD_SIZES = {38: 26, 44: 30, 50: 36, 56: 42}
OLD_KOZIE_SIZE = 50  # what Kozie 1.2-1.6 set on first run


def subtitle_size():
    """(name, px) of the current subtitle size; a size set outside Kozie shows as "<px> px"."""
    px = get(SIZE_SETTING)
    for name, value in SUBTITLE_SIZES:
        if px == value:
            return name, px
    return ("%s px" % px if isinstance(px, int) else "Medium"), px


def size_label(name):
    """A size's name as she reads it (in her language); a size set outside Kozie as it is."""
    from .text import t
    keys = {"Small": "size_small", "Medium": "size_medium", "Large": "size_large", "Extra large": "size_xl"}
    return t(keys[name]) if name in keys else name


def size_labels():
    return [size_label(n) for n, _ in SUBTITLE_SIZES]


def publish_subtitle_size():
    """The player's Subtitles list shows the current size from this Home property."""
    name, _ = subtitle_size()
    xbmcgui.Window(10000).setProperty("Kozie.SubtitleSize", size_label(name))
    return name


def set_subtitle_size(px):
    if px not in [v for _, v in SUBTITLE_SIZES]:
        raise ValueError("not a Kozie subtitle size: %r" % (px,))
    done = put(SIZE_SETTING, px)
    publish_subtitle_size()
    return done


def next_subtitle_size():
    """One step bigger, wrapping from Extra large back to Small. Returns the new size's name."""
    _, px = subtitle_size()
    sizes = [v for _, v in SUBTITLE_SIZES]
    bigger = [v for v in sizes if isinstance(px, int) and v > px]
    new = bigger[0] if bigger else sizes[0]
    if not set_subtitle_size(new):
        return None
    return [n for n, v in SUBTITLE_SIZES if v == new][0]


def smaller_subtitles_2():
    """Once (2.0.1): a box on one of Kozie's earlier sizes moves to the same step of the new,
    smaller ones. A size picked outside Kozie is left alone. None if Kodi could not be asked."""
    px = get(SIZE_SETTING)
    if px is None:
        return None
    if px in OLD_SIZES:
        return set_subtitle_size(OLD_SIZES[px])
    return True


def smaller_default_subtitles():
    """Once (1.7): installs still on the 50 px Kozie set before go to Medium (44). Any other size,
    including one picked in Kodi's own settings, is left alone. None if Kodi could not be asked."""
    px = get(SIZE_SETTING)
    if px is None:
        return None
    if px == OLD_KOZIE_SIZE:
        return put(SIZE_SETTING, 44)   # 1.7's Medium; smaller_subtitles_2 then moves it on
    return True


def apply_subtitle_style():
    """Once (first run): set the modern subtitle look on settings still at Kodi's default.
    Returns the list of settings changed; None if Kodi could not be asked."""
    changed = []
    for setting, default, value in SUBTITLES:
        current = get(setting)
        if current is None:
            return None
        if _same(current, default) and not _same(current, value) and put(setting, value):
            changed.append(setting)
    return changed


# Kozie's earlier look, which apply_plain_subtitles replaces once where it is still in place.
OLD_LOOK = (("subtitles.bordersize", 25, 0), ("subtitles.blur", 15, 0), ("subtitles.shadowopacity", 60, 40))


def apply_plain_subtitles():
    """Once: move a box that has Kozie's earlier outlined look to the plain one. Only settings
    still at that earlier Kozie value (or Kodi's default outline) change. Returns the list of
    settings changed; None if Kodi could not be asked."""
    changed = []
    for setting, old, value in OLD_LOOK:
        current = get(setting)
        if current is None:
            return None
        if _same(current, old) and put(setting, value):
            changed.append(setting)
    return changed


def _skin_fonts_dir():
    try:
        return os.path.join(xbmcvfs.translatePath(xbmcaddon.Addon(SKIN).getAddonInfo("path")), "fonts")
    except RuntimeError:
        return ""


def install_subtitle_font():
    """Copy Inter (OFL licence, shipped with the skin) into Kodi's user fonts folder, where Kodi 21
    looks for extra subtitle fonts. Kodi lists new fonts after its next start. True when present."""
    src = _skin_fonts_dir()
    dst = xbmcvfs.translatePath(USER_FONTS)
    if not src or not all(os.path.isfile(os.path.join(src, f)) for f in FONT_FILES):
        return False
    try:
        os.makedirs(dst, exist_ok=True)
        for name in FONT_FILES:
            target = os.path.join(dst, name)
            if not os.path.exists(target):
                tmp = target + ".tmp"
                shutil.copyfile(os.path.join(src, name), tmp)
                os.replace(tmp, target)
    except OSError as exc:
        xbmc.log("[Kozie] subtitle font copy failed: %s" % exc, xbmc.LOGDEBUG)
        return False
    return True


def font_listed():
    """True when Kodi offers Inter as a subtitle font (fonts are read when Kodi starts)."""
    try:
        res = kodi.jsonrpc("Settings.GetSettings", {"level": "expert",
                                                    "filter": {"section": "player", "category": "subtitles"}})
    except (RuntimeError, ValueError, TypeError, AttributeError):
        return False
    for s in res.get("settings", []) if isinstance(res, dict) else []:
        if s.get("id") == FONTNAME:
            return any(o.get("value") == FONT_FAMILY for o in s.get("options", []) if isinstance(o, dict))
    return False


def apply_subtitle_font():
    """Use Inter for subtitles once Kodi lists it, only if the font is still Kodi's default.
    Returns True when finished (set, or left alone because someone chose another font)."""
    current = get(FONTNAME)
    if current is None:
        return False
    if not _same(current, FONT_DEFAULT):
        return True
    if not install_subtitle_font() or not font_listed():
        return False  # try again on the next start
    return put(FONTNAME, FONT_FAMILY)


# ---------------------------------------------------------------- bigger text / high contrast

KOZIE_SKINS = kodi.KOZIE_SKINS


def _skin_file(*parts):
    """A file in the Kozie skin."""
    current = xbmc.getSkinDir()
    try:
        base = xbmcvfs.translatePath(xbmcaddon.Addon(current if current in KOZIE_SKINS else SKIN).getAddonInfo("path"))
    except RuntimeError:
        return ""
    return os.path.join(base, *parts)


def _has_fontset(name):
    path = _skin_file("1080i", "Font.xml")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return re.search(r'<fontset\s+id="%s"' % re.escape(name), f.read()) is not None
    except (OSError, UnicodeDecodeError):
        return False


def large_available():
    return _has_fontset(FONT_LARGE)


def all_languages_available():
    return _has_fontset(FONT_ALL)


def all_languages_on():
    return get(FONT_SETTING) == FONT_ALL


def set_all_languages(on):
    """Switch between Kozie's font and the same styles in a font that draws every script.
    Kodi reloads the skin. Returns True when Kodi now has what was asked for."""
    if on and not all_languages_available():
        return False
    current = get(FONT_SETTING)
    if on:
        return current == FONT_ALL or put(FONT_SETTING, FONT_ALL)
    if current != FONT_ALL:
        return True  # never touch any other font set
    return put(FONT_SETTING, FONT_NORMAL)


def contrast_available():
    path = _skin_file("colors", COLORS_HIGH + ".xml")
    return bool(path) and os.path.isfile(path)


def big_text_on():
    return get(FONT_SETTING) == FONT_LARGE


def high_contrast_on():
    return str(get(COLORS_SETTING) or "").lower() in (COLORS_HIGH.lower(), COLORS_HIGH.lower() + ".xml")


def set_big_text(on):
    """Switch Kodi's skin font between Kozie's Default and Large sets. Kodi reloads the skin.
    Returns True when Kodi now has what was asked for; False if Large isn't in this skin."""
    if on and not large_available():
        return False
    current = get(FONT_SETTING)
    if on:
        return current == FONT_LARGE or put(FONT_SETTING, FONT_LARGE)
    if current != FONT_LARGE:
        return True  # never touch any other font set
    return put(FONT_SETTING, FONT_NORMAL)


def set_high_contrast(on):
    """Switch Kodi's skin colours between Kozie's default colours and the High contrast file."""
    if on and not contrast_available():
        return False
    current = str(get(COLORS_SETTING) or "")
    if on:
        return high_contrast_on() or put(COLORS_SETTING, COLORS_HIGH)
    if current.lower() not in (COLORS_HIGH.lower(), COLORS_HIGH.lower() + ".xml"):
        return True  # never touch any other colour file
    return put(COLORS_SETTING, COLORS_NORMAL)


def lowercase_contrast_file():
    """Once (2.0.3): the High contrast colour file is now "high contrast.xml" (Kodi's add-on rules
    want lower-case file names). Point Kodi at the new name if it used the old one. None if Kodi
    could not be asked."""
    current = get(COLORS_SETTING)
    if current is None:
        return None
    if str(current) in ("High contrast", "High contrast.xml"):
        return put(COLORS_SETTING, COLORS_HIGH)
    return True


# ---------------------------------------------------------------- OK opens the title page

SELECT_ACTION = "myvideos.selectaction"   # 3 = Show information


def ok_opens_title_page():
    """Once: OK on a film or show in a browse screen opens its title page (Kozie 2), unless
    someone already chose something other than Kodi's default (1, play). Returns True when done."""
    current = get(SELECT_ACTION)
    if current is None:
        return False
    if current == 1:
        return put(SELECT_ACTION, 3)
    return True


# ---------------------------------------------------------------- less movement

REDUCE_MOTION = "Kozie.ReduceMotion"  # skin bool from Team C: turns off background zoom animations


def reduce_motion_on():
    return kodi.cond("Skin.HasSetting(%s)" % REDUCE_MOTION)


def set_reduce_motion(on):
    """A skin bool, so Kodi needs no reload. Only meaningful while Kozie is the skin."""
    if not kodi.on_kozie():
        return False
    kodi.set_skin_bool(REDUCE_MOTION, on)
    # Kodi's own slow pan and zoom in a photo slideshow follows the same choice (2.5).
    put(SLIDESHOW_MOTION, not on)
    return True


SLIDESHOW_MOTION = "slideshow.displayeffects"   # Kodi's pan-and-zoom on photos in a slideshow


CINEMATIC_MOTION = "Kozie.CinematicMotion"  # skin bool (2.2): the slow push-in on still pictures


def cinematic_motion_on():
    return kodi.cond("Skin.HasSetting(%s)" % CINEMATIC_MOTION)


def set_cinematic_motion(on):
    """Off by default; a skin bool like Reduce motion, so Kodi needs no reload."""
    if not kodi.on_kozie():
        return False
    kodi.set_skin_bool(CINEMATIC_MOTION, on)
    return True


def video_file_thumbs():
    """Files in the side menu (Kozie 2.8): videos on a USB drive or share show a still from the video
    as their picture, and their length and quality, like a streaming app. Kodi makes those itself
    once "Extract thumbnails" and "Extract video information" are on; turn on whichever is off,
    once, and never turn either off."""
    done = True
    for setting in ("myvideos.extractthumb", "myvideos.extractflags"):
        current = get(setting)
        if current is None:
            return False   # Kodi isn't answering yet: try again next start
        if current is False and not put(setting, True):
            done = False
    return done


def hide_parent_folder_item():
    """Lists opened from a row (a genre, a Trakt list) start on the first title, not on a ".." tile.
    Kodi's "Show parent folder items" is on by default; turn it off once, only if it is still on."""
    current = get("filelists.showparentdiritems")
    if current is None:
        return False
    if current is True:
        return put("filelists.showparentdiritems", False)
    return True
