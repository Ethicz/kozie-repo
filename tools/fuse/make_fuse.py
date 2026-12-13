#!/usr/bin/env python3
"""Build Kozie Fuse (addons/skin.kozie.fuse): Kozie's screens with Arctic Fuse 3's player.

Kozie Fuse looks like Kozie: Home, the menu rail, rows, title pages, settings and every pop-up are
Kozie's own (addons/skin.streamline). What happens while a video plays comes from Arctic Fuse 3 by
jurialmunkey: the player screen, its controls and info panels, the seek bar, and its audio,
subtitle and video menus and subtitle search. Kozie Helper leaves subtitles and the player alone
under this skin (kodi.kozie_player()).

Arctic Fuse 3 is licensed CC BY-NC-SA 4.0, so Kozie Fuse is too: it credits jurialmunkey, says
what changed, stays non-commercial and uses the same licence.

This script is the source of truth for Kozie Fuse; never edit the built skin by hand. It takes:
  - Kozie from addons/skin.streamline (as it is in this checkout), and
  - Arctic Fuse 3 from the exact published release (UPSTREAM, checked against its SHA-256),
and joins them. To move to a newer Arctic Fuse 3, change UPSTREAM and run it again.

How the two fit together without touching each other:
  - Their include, variable and expression names never overlap (checked; the build stops if they
    ever do). Kozie's include files are renamed Kozie_*.xml so file names can't clash either.
  - Arctic Fuse 3 sets control defaults for every control type, which would restyle Kozie's
    screens. Its defaults become named includes (FuseDefaults_<type>) appended to Fuse's own
    controls only, the same place Kodi would have put them.
  - Kozie's text numbers move up by 1000 (31xxx to 32xxx) so they don't collide with Fuse's.
  - Only the Fuse include files the player screens actually use are copied.

    python3 tools/fuse/make_fuse.py            # build addons/skin.kozie.fuse
"""
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from lxml import etree
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "addons" / "skin.kozie.fuse"
KOZIE = ROOT / "addons" / "skin.streamline"
CACHE = Path(os.environ.get("KOZIE_FUSE_CACHE", "/tmp/kozie-fuse-cache"))
HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "overlay"

# The published Kodi 21 (Omega) build from jurialmunkey's repository.
UPSTREAM = {
    "id": "skin.arctic.fuse.3",
    "version": "3.6.3",
    "url": "https://raw.githubusercontent.com/jurialmunkey/repository.jurialmunkey/master/"
           "omega/zips/skin.arctic.fuse.3/skin.arctic.fuse.3-3.6.3.zip",
    "sha256": "fd0e9c1e951917b8b4f16491739c57fc01153b97105abb9d4dd62c160573aedb",
}

# Jimmy (Dec 2026): ship this as Kozie itself, so boxes on Kozie update to it. The same build is
# written twice: as Kozie (dist/skin.streamline, published) and as Kozie Fuse (kept for testing
# side by side with the original). addons/skin.streamline stays Kozie's own source, untouched.
RELEASE = ROOT / "dist" / "skin.streamline"
KOZIE_RELEASE = (HERE / "KOZIE_VERSION").read_text(encoding="utf-8").strip()
MARKER = "Kozie_FusePlayer.xml"   # Kozie Helper looks for this: the player here is Fuse's

ID = "skin.kozie.fuse"
NAME = "Kozie Fuse"
VERSION = (HERE / "VERSION").read_text(encoding="utf-8").strip()
HELPER = ("script.streamline.helper", "2.14.0")   # knows to leave the player to Fuse here

# Arctic Fuse 3's screens Kozie Fuse uses: everything shown while a video plays, and the
# settings panels and slider the player opens (audio, subtitle and video settings sit beside the
# video instead of covering it; Kozie Settings has its own window and isn't affected).
PLAYER_WINDOWS = [
    "DialogSettings.xml", "DialogSlider.xml",
    "VideoFullScreen.xml", "VideoOSD.xml", "VideoOSDBookmarks.xml", "DialogSeekBar.xml",
    "DialogFullScreenInfo.xml", "DialogSubtitles.xml", "DialogPlayerProcessInfo.xml",
    "Custom_1140_OSD_Playlist.xml", "Custom_1141_OSD_Cast.xml", "Custom_1143_OSD_NextOverlay.xml",
    "Custom_1145_OSD_InfoPanel.xml", "Custom_1146_OSD_AudioStreams.xml",
    "Custom_1147_OSD_SubtitleStreams.xml", "Custom_1148_OSD_VideoStreams.xml",
    "Custom_1149_OSD_PlaybackSpeed.xml", "Custom_1152_OSD_VideoInfoOverlay.xml",
    "Custom_1153_OSD_VideoInfoOverlayTop.xml", "Custom_1193_VideoOSDInfo.xml",
]
# Fuse's add-on dependencies Kozie doesn't need (no Fuse start screen, weather or picture
# effects; the player's fonts come from the skin itself), so updating Kozie needs nothing new
# beyond SkinVariables and the studio logos from Kodi's own repository.
DROP_IMPORTS = {"resource.images.arctic.splash", "resource.images.weathericons.white",
                "script.texturemaker", "resource.font.inter.unicode"}
KODI_TYPES = ["button", "colorbutton", "edit", "epggrid", "fadelabel", "fixedlist",
              "gamecontroller", "gamecontrollerlist", "gamewindow", "group", "grouplist", "image",
              "label", "list", "mover", "multiimage", "panel", "progress", "radiobutton", "ranges",
              "renderaddon", "resize", "rss", "scrollbar", "slider", "sliderex", "spincontrol",
              "spincontrolex", "textbox", "togglebutton", "videowindow", "visualisation",
              "wraplist"]
STRING_SHIFT = 1000
KOZIE_RADIUS = 10   # Kozie's button and row corners (media/kozie/panel.png), in screen pixels


def die(msg):
    sys.exit("make_fuse: " + msg)


# ----- Arctic Fuse 3 ---------------------------------------------------------------------------

def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / os.path.basename(UPSTREAM["url"])
    if cached.exists():
        data = cached.read_bytes()
    else:
        with urllib.request.urlopen(UPSTREAM["url"], timeout=120) as r:
            data = r.read()
    if hashlib.sha256(data).hexdigest() != UPSTREAM["sha256"]:
        die("downloaded Arctic Fuse 3 does not match its pinned SHA-256; refusing to build")
    cached.write_bytes(data)
    return data


def unpack(data, into):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        prefix = UPSTREAM["id"] + "/"
        for info in z.infolist():
            name = info.filename
            if not name.startswith(prefix) or ".." in name.split("/") or name.startswith("/"):
                die("unexpected path in upstream zip: %s" % name)
            rel = name[len(prefix):]
            if not rel or name.endswith("/"):
                continue
            dst = into / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(z.read(info))


def rename_upstream(fuse):
    """Upstream names its own add-on id in paths; Kozie Fuse keeps its own settings."""
    for path in list(fuse.rglob("*.xml")) + list(fuse.rglob("*.json")):
        s = path.read_text(encoding="utf-8")
        if UPSTREAM["id"] in s:
            path.write_text(s.replace(UPSTREAM["id"], ID), encoding="utf-8")


def _swap(path, old, new):
    s = path.read_text(encoding="utf-8")
    if s.count(old) != 1:
        die("%s no longer has the expected text; review this change: %r" % (path.name, old[:80]))
    path.write_text(s.replace(old, new), encoding="utf-8")


def kozie_player_colors(fuse):
    """Fuse's player in Kozie's colors: Midnight ground, smoked glass panels, red progress."""
    _swap(fuse / "1080i" / "Includes_Colors.xml",
          "        <value>ff03b585</value>\n    </variable>\n\n    <!-- Mouse Pointer -->",
          "        <value>ffe62e42</value>\n    </variable>\n\n    <!-- Mouse Pointer -->")
    # Text on the highlight: white only with a colored highlight. With the default (white)
    # highlight it is always dark, even if the white-text setting was left on, so a focused row
    # or button can never turn white on white (Kozie 2.7.4).
    _swap(fuse / "1080i" / "Includes_Colors.xml",
          """    <variable name="ColorSelected">
        <value condition="!Skin.HasSetting(RevertSelectedText)">ff272727</value>""",
          """    <variable name="ColorSelected">
        <value condition="!Skin.HasSetting(RevertSelectedText) | String.IsEmpty(Skin.String(focuscolor.name))">ff272727</value>""")
    _swap(fuse / "1080i" / "Includes_Colors.xml",
          """    <variable name="ColorSelectedInverted">
        <value condition="!Skin.HasSetting(RevertSelectedText)">ffffffff</value>""",
          """    <variable name="ColorSelectedInverted">
        <value condition="!Skin.HasSetting(RevertSelectedText) | String.IsEmpty(Skin.String(focuscolor.name))">ffffffff</value>""")
    # The player clock shows the temperature only when there is weather (Kozie has none).
    _swap(fuse / "1080i" / "Includes_Furniture.xml",
          '<value condition="!Skin.HasSetting(Header.DisableWeather)">$INFO[Weather.Temperature]</value>',
          '<value condition="!Skin.HasSetting(Header.DisableWeather) + Weather.IsFetched">$INFO[Weather.Temperature]</value>')


# ----- The player in Kozie's style (Kozie 2.7.1) -------------------------------------------
# Looks only: every change below is a picture, color, font, text or label position. No button,
# list, action, window or remote navigation changes.

KOZIE_LOOK_STRINGS = {32990: "Down for", 32991: "Right for"}

PANELS_OPEN = ("Window.IsVisible(DialogSettings.xml) | Window.IsVisible(DialogSlider.xml) | "
               "Window.IsVisible(DialogSubtitles.xml) | Window.IsVisible(1146) | Window.IsVisible(1147) | "
               "Window.IsVisible(1148) | Window.IsVisible(1149)")

KOZIE_LOOK_INCLUDES = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Kozie's style for Arctic Fuse 3's player (built by tools/fuse/make_fuse.py). Labels only. -->
<includes>
    <!-- 1. Title and episode top left, clock and "Ends at" top right, as in Kozie's own player. -->
    <include name="KozieFuse.Player.Header">
        <control type="group">
            <left>view_pad</left>
            <right>view_pad</right>
            <height>180</height>
            <control type="label">
                <left>0</left>
                <width>1200</width>
                <top>Kozie.Player.TitleTop</top>
                <height>Kozie.Player.TitleH</height>
                <aligny>center</aligny>
                <font>Kozie.Heading</font>
                <textcolor>Kozie.Text</textcolor>
                <label>$VAR[Kozie.Player.Title]</label>
            </control>
            <control type="label">
                <left>0</left>
                <width>1200</width>
                <top>Kozie.Player.SubTop</top>
                <height>Kozie.Player.SubH</height>
                <aligny>center</aligny>
                <font>Kozie.Body</font>
                <textcolor>Kozie.TextDim</textcolor>
                <label>$VAR[Kozie.Player.Sub]</label>
            </control>
            <control type="label">
                <right>0</right>
                <width>500</width>
                <top>Kozie.Player.TitleTop</top>
                <height>Kozie.Player.TitleH</height>
                <align>right</align>
                <aligny>center</aligny>
                <font>Kozie.Heading</font>
                <textcolor>Kozie.Text</textcolor>
                <label>$INFO[System.Time]</label>
            </control>
            <control type="label">
                <right>0</right>
                <width>500</width>
                <top>Kozie.Player.SubTop</top>
                <height>Kozie.Player.SubH</height>
                <align>right</align>
                <aligny>center</aligny>
                <font>Kozie.Body</font>
                <textcolor>Kozie.TextDim</textcolor>
                <label>$VAR[Kozie.Player.EndsAt]</label>
                <visible>![%(panels)s]</visible>
            </control>
        </control>
    </include>
    <!-- 8. Above the bar: "Paused", "Seeking +00:10", chapter or cache, in Kozie's type. -->
    <include name="KozieFuse.Player.State">
        <control type="label">
            <left>view_pad</left>
            <right>view_pad</right>
            <top>770</top>
            <height>80</height>
            <aligny>center</aligny>
            <font>Kozie.Body</font>
            <textcolor>Kozie.Text</textcolor>
            <label>$VAR[Label_OSD_Header]</label>
        </control>
    </include>
</includes>
""" % {"panels": PANELS_OPEN}


def kozie_player_look(fuse):
    d = fuse / "1080i"
    # 1 and 8: Kozie's header (with the clock) and Kozie-style state text, in place of Fuse's
    # "Paused / Playing" heading with its rule and Fuse's clock. "Playing" alone isn't shown.
    _swap(d / "DialogSeekBar.xml",
          """                        <control type="group">
                            <include>OSD_HideControls</include>
                            <include content="Furniture_Header">
                                <param name="label">$VAR[Label_OSD_Header]</param>
                                <param name="include_right">false</param>
                                <param name="textcolor">main_fg_90</param>
                                <param name="top">770</param>
                            </include>
                        </control>""",
          """                        <control type="group">
                            <include>OSD_HideControls</include>
                            <include>KozieFuse.Player.State</include>
                        </control>""")
    _swap(d / "DialogSeekBar.xml",
          """                <control type="group">
                    <include>Animation_OSD_HideForInfoDialog</include>
                    <control type="group">
                        <include>Animation_OSD_Seekbar_Slide</include>""",
          """                <control type="group">
                    <include>Animation_OSD_HideForInfoDialog</include>
                    <include>KozieFuse.Player.Header</include>
                    <control type="group">
                        <include>Animation_OSD_Seekbar_Slide</include>""")
    _swap(d / "DialogSeekBar.xml",
          """                <include content="Furniture_Header">
                    <param name="include_left">false</param>
                    <param name="textcolor">main_fg_90</param>
                </include>""",
          "")
    _swap(d / "Includes_Labels.xml", "        <value>$LOCALIZE[31134]</value>\n", "")
    # 2. The bar fills in Kozie red (or the color chosen in Kozie Settings, Kozie 2.7.3: Fuse's
    #    watched/progress color, whose default is Kozie red here); times read 52:10 and
    #    -1:08:00 (time left), like Kozie.
    for info in ("Player.HasMedia + !Pvr.IsPlayingTv", "Pvr.IsPlayingTv"):
        _swap(d / "Includes_OSD.xml",
              """            <visible>%s</visible>
            <texturebg colordiffuse="00ffffff" border="12,0,12,0">progress/progress-nib.png</texturebg>
        </control>""" % info,
              """            <visible>%s</visible>
            <texturebg colordiffuse="00ffffff" border="12,0,12,0">progress/progress-nib.png</texturebg>
            <include content="Texture_Progress_Mid">
                <param name="colordiffuse">$VAR[ColorWatchedProgress]</param>
            </include>
        </control>""" % info)
    _swap(d / "Includes_Labels.xml",
          "        <value>$INFO[Player.Time(hh:mm:ss)]</value>\n    </variable>",
          "        <value>$INFO[Player.Time]</value>\n    </variable>")
    _swap(d / "Includes_Labels.xml",
          "        <value>$INFO[Player.Duration(hh:mm:ss)]</value>\n    </variable>",
          "        <value>$INFO[Player.TimeRemaining,-,]</value>\n    </variable>")
    # 3. Buttons: Kozie's rounded squares (dim when resting, white when chosen) and its CC icon.
    _swap(d / "Includes_Defaults.xml",
          """        <param name="back_colordiffuse">00ffffff</param>
        <definition>
            <height>80</height>
            <width>80</width>
            <include>Texture_Circle_Highlight_Focus_V</include>
            <texturenofocus colordiffuse="$PARAM[back_colordiffuse]">common/circle.png</texturenofocus>""",
          """        <param name="back_colordiffuse">99212a36</param>
        <definition>
            <height>80</height>
            <width>80</width>
            <texturefocus border="16" colordiffuse="$VAR[ColorHighlight]">kozie/panel.png</texturefocus>
            <texturenofocus border="16" colordiffuse="$PARAM[back_colordiffuse]">kozie/panel.png</texturenofocus>""")
    _swap(d / "VideoOSD.xml", "special://skin/extras/icons/quote.png", "special://skin/extras/icons/kozie-cc.png")
    _swap(d / "Custom_1147_OSD_SubtitleStreams.xml", "special://skin/extras/icons/quote.png",
          "special://skin/extras/icons/kozie-cc.png")   # the same button while its list shows
    _swap(d / "Includes_Labels.xml",
          '<value condition="Player.Seeking + !String.IsEmpty(Player.SeekTime)">$INFO[Player.SeekTime(hh:mm:ss)]</value>',
          '<value condition="Player.Seeking + !String.IsEmpty(Player.SeekTime)">$INFO[Player.SeekTime]</value>')
    # 4. Kozie's typeface (Inter Display) for the player's regular and bold text.
    for weight in ("Regular", "Bold"):
        font = d / "Includes_Font.xml"
        text = font.read_text(encoding="utf-8")
        if "Inter-%s.ttf" % weight not in text:
            die("Fuse no longer uses Inter-%s.ttf; review kozie_player_look" % weight)
        font.write_text(text.replace("Inter-%s.ttf" % weight, "InterDisplay-%s.ttf" % weight), encoding="utf-8")
    # 5. Audio, subtitle and video panels: one sheet of Kozie's smoked glass holds the whole
    #    panel (the "6 items" line, the list, the heading and its "Select" hint: y 108 to 784),
    #    and the heading is a normal size instead of a poster title. While an offset slider is
    #    open, Fuse draws its heading and ruler in the slider's own window, which sits below the
    #    panels: glass here would cover them. So the panel then splits at y 592: the top part
    #    (rounded only at the top) stays here, and the slider window draws the rest down to 876
    #    (rounded only at the bottom) under its ruler. Same color, edge to edge: one sheet.
    _swap(d / "Dialog_DialogSettings.xml",
          """            <top>180</top>
            <height>400</height>
            <control type="grouplist" id="5">""",
          """            <top>180</top>
            <height>400</height>
            <control type="image">
                <left>-24</left>
                <right>16</right>
                <top>-72</top>
                <bottom>-204</bottom>
                <texture border="16" colordiffuse="Kozie.Glass">kozie/panel.png</texture>
                <visible>!Window.IsVisible(DialogSlider.xml)</visible>
            </control>
            <control type="image">
                <left>-24</left>
                <right>16</right>
                <top>-72</top>
                <bottom>-12</bottom>
                <texture border="16" colordiffuse="Kozie.Glass">kozie/fuse-glass-top.png</texture>
                <visible>Window.IsVisible(DialogSlider.xml)</visible>
            </control>
            <control type="grouplist" id="5">""")
    _swap(d / "Dialog_DialogSettings.xml", "<font>font_title_midi</font>", "<font>Kozie.Heading</font>")
    # The short track lists shown while the audio or subtitle button is highlighted get the same
    # one-sheet panel. Fuse lines their rows (and the "2 items" line above them) up at the bottom
    # of a five-row box, so the sheet starts where that line does for 1 to 5 or more rows and
    # always ends under the heading's "Select" hint, like the settings panel.
    glass = ""
    for rows in (1, 2, 3, 4, 5):
        shown = ("Integer.IsGreater(Container($PARAM[id]).NumItems,4)" if rows == 5
                 else "Integer.IsEqual(Container($PARAM[id]).NumItems,%d)" % rows)
        top = 108 + (5 - rows) * 80
        for bottom, slider, texture in ((784, "!", "panel"), (592, "", "fuse-glass-top")):
            glass += """            <control type="image">
                <right>-64</right>
                <width>848</width>
                <top>%d</top>
                <height>%d</height>
                <texture border="16" colordiffuse="Kozie.Glass">kozie/%s.png</texture>
                <visible>%s + %sWindow.IsVisible(DialogSlider.xml)</visible>
            </control>
""" % (top, bottom - top, texture, shown, slider)
    _swap(d / "Includes_OSD.xml",
          """            <include content="List_Core">
                <param name="orientation">vertical</param>
                <param name="id">$PARAM[id]</param>
                <param name="item_w">osd_streamrow_w</param>""",
          glass + """            <include content="List_Core">
                <param name="orientation">vertical</param>
                <param name="id">$PARAM[id]</param>
                <param name="item_w">osd_streamrow_w</param>""")
    # The bottom part of the panel while an offset slider is open (see 5) when the slider was
    # opened from one of the panels; a slider opened straight from the player (a remote's
    # subtitle-delay button, say) gets a whole panel of its own around its heading and ruler.
    _swap(d / "DialogSlider.xml",
          """            <visible>!Window.IsVisible(DialogSeekBar.xml)</visible>
        </control>
""",
          """            <visible>!Window.IsVisible(DialogSeekBar.xml)</visible>
        </control>

        <control type="image">
            <right>16</right>
            <width>848</width>
            <top>592</top>
            <height>284</height>
            <texture border="16" colordiffuse="Kozie.Glass">kozie/fuse-glass-bottom.png</texture>
            <visible>Window.IsVisible(DialogSettings.xml) | Window.IsVisible(1146) | Window.IsVisible(1147) | Window.IsVisible(1148)</visible>
        </control>
        <control type="image">
            <right>16</right>
            <width>848</width>
            <top>576</top>
            <height>300</height>
            <texture border="16" colordiffuse="Kozie.Glass">kozie/panel.png</texture>
            <visible>![Window.IsVisible(DialogSettings.xml) | Window.IsVisible(1146) | Window.IsVisible(1147) | Window.IsVisible(1148)]</visible>
        </control>
""")
    # 6. Hints: one quiet line, "Down for bookmarks and chapters", centered.
    _swap(d / "Includes_OSD.xml",
          """            <font>font_tiny_bold</font>
            <label>$PARAM[label]:  </label>""",
          """            <font>font_tiny</font>
            <label>$PARAM[label] </label>""")
    _swap(d / "Includes_OSD.xml", '<param name="label">$LOCALIZE[31594]</param>', '<param name="label">$LOCALIZE[32990]</param>')
    _swap(d / "Includes_OSD.xml", '<param name="label">$LOCALIZE[31595]</param>', '<param name="label">$LOCALIZE[32991]</param>')
    _swap(d / "Includes_OSD.xml",
          """                <control type="grouplist">
                    <left>68</left>
                    <orientation>horizontal</orientation>
                    <align>left</align>
                    <control type="image">
                        <height>40</height>
                        <width>40</width>
                        <aspectratio>keep</aspectratio>
                        <texture colordiffuse="main_fg_30">special://skin/extras/icons/arrow-$PARAM[arrow_direction].png</texture>
                    </control>""",
          """                <control type="grouplist">
                    <left>0</left>
                    <orientation>horizontal</orientation>
                    <align>center</align>""")
    _swap(d / "Includes_OSD.xml",
          """                        <font>font_tiny</font>
                        <label>$PARAM[label]</label>""",
          """                        <font>font_tiny</font>
                        <label>[LOWERCASE]$PARAM[label][/LOWERCASE]</label>""")
    # 7. Chapter and bookmark captions: the time small and dim, the name in bold under it.
    lay = d / "Includes_Layouts.xml"
    text = lay.read_text(encoding="utf-8")
    old = '<param name="label">$PARAM[label]$INFO[ListItem.Label2, - ,]</param>'
    if text.count(old) != 2:
        die("Fuse's row captions changed; review kozie_player_look")
    text = text.replace(old, '<param name="label">$INFO[ListItem.Label2,[COLOR main_fg_50],[/COLOR][CR]][B]$PARAM[label][/B]</param>', 1)
    lay.write_text(text, encoding="utf-8")


def kozie_player_look_files():
    """After joining: the header and state includes, their words, and Kozie's CC icon."""
    d = OUT / "1080i"
    (d / "Kozie_FusePlayerLook.xml").write_text(KOZIE_LOOK_INCLUDES, encoding="utf-8")
    inc = d / "Includes.xml"
    s = inc.read_text(encoding="utf-8")
    inc.write_text(s.replace("</includes>", '    <include file="Kozie_FusePlayerLook.xml"/>\n</includes>'), encoding="utf-8")
    po = OUT / "language" / "resource.language.en_gb" / "strings.po"
    text = po.read_text(encoding="utf-8")
    for num, words in KOZIE_LOOK_STRINGS.items():
        if 'msgctxt "#%d"' % num in text:
            die("text number %d is taken" % num)
        text += '\nmsgctxt "#%d"\nmsgid "%s"\nmsgstr ""\n' % (num, words)
    po.write_text(text, encoding="utf-8")
    # Kozie's closed-captions glyph (Font Awesome, as Kozie's own player used), drawn the way
    # Fuse's icons are: white on clear, 128 px, the glyph about 64 px wide.
    from PIL import ImageFont
    k = 4
    big = Image.new("LA", (128 * k, 128 * k), (255, 0))
    fa_big = ImageFont.truetype(str(OUT / "fonts" / "fa-solid-900.ttf"), 52 * k)   # about 64 px wide
    dr = ImageDraw.Draw(big)
    box = dr.textbbox((0, 0), "", font=fa_big)
    w, h = box[2] - box[0], box[3] - box[1]
    dr.text(((128 * k - w) / 2 - box[0], (128 * k - h) / 2 - box[1]), "", font=fa_big, fill=(255, 255))
    big.resize((128, 128), Image.LANCZOS).save(OUT / "extras" / "icons" / "kozie-cc.png")
    # Kozie's panel picture split in two: rounded at the top only, and at the bottom only.
    with Image.open(OUT / "media" / "kozie" / "panel.png") as panel:
        panel = panel.convert("RGBA")
        w, h = panel.size
        middle = panel.crop((0, h // 2, w, h // 2 + 1))
        top = panel.copy()
        bottom = panel.copy()
        for y in range(h // 2, h):
            top.paste(middle, (0, y))
        for y in range(0, h // 2):
            bottom.paste(middle, (0, y))
        top.save(OUT / "media" / "kozie" / "fuse-glass-top.png")
        bottom.save(OUT / "media" / "kozie" / "fuse-glass-bottom.png")


def _parse(path):
    parser = etree.XMLParser(remove_blank_text=False, strip_cdata=False, resolve_entities=False)
    return etree.parse(str(path), parser)


def _write(tree, path):
    tree.write(str(path), xml_declaration=True, encoding="UTF-8")


def defaults_to_includes(fuse):
    """Fuse's <default type="x"> blocks would apply to Kozie's controls too. Turn each into a
    named include and append it to Fuse's own controls only (where Kodi would have appended the
    default), including controls whose type comes from an include parameter."""
    d1080 = fuse / "1080i"
    dpath = d1080 / "Includes_Defaults.xml"
    tree = _parse(dpath)
    root = tree.getroot()
    found = set()
    for el in list(root):
        if el.tag == "default":
            t = el.get("type")
            found.add(t)
            el.tag = "include"
            del el.attrib["type"]
            el.set("name", "FuseDefaults_" + t)
    for t in KODI_TYPES:
        if t not in found:   # for controls whose type comes from a parameter; changes nothing
            empty = etree.SubElement(root, "include")
            empty.set("name", "FuseDefaults_" + t)
            etree.SubElement(empty, "visible").text = "true"
            empty.tail = "\n"
    _write(tree, dpath)
    for path in d1080.glob("*.xml"):
        if path.name in ("Font.xml",):
            continue
        tree = _parse(path)
        changed = False
        for ctl in tree.getroot().iter("control"):
            t = ctl.get("type")
            if not t or ("$" not in t and t not in found):
                continue
            inc = etree.SubElement(ctl, "include")
            inc.text = "FuseDefaults_" + t
            changed = True
        if changed:
            _write(tree, path)


def _defs(path):
    s = path.read_text(encoding="utf-8")
    return s, re.findall(r'<(include|variable|expression)\s+name="([^"]+)"', s)


def _refs(text):
    """Names a piece of skin uses. A name built from a parameter (Texture_Progress_$PARAM[size])
    comes back as a pattern ("include~", regex) matching every name it could be."""
    r = set()
    names = [c or p.strip() for c, p in re.findall(r'<include(?:\s+content="([^"]+)")?[^>/]*>([^<]*)</include>', text)]
    names += re.findall(r'<include content="([^"]+)"', text)
    for name in names:
        if not name:
            continue
        if "$" in name:
            pattern = re.sub(r"\\\$(PARAM|INFO|VAR|EXP)\\\[[^\]]*\\\]", ".*", re.escape(name))
            if pattern.replace(".*", ""):
                r.add(("include~", pattern))
        else:
            r.add(("include", name))
    r.update(("param", v.strip()) for v in re.findall(r'<param name="[^"]+">([^<]+)</param>', text))
    r.update(("param", v.strip()) for v in re.findall(r'<param name="[^"]+" value="([^"]+)"', text))
    r.update(("variable", n.split(",")[0]) for n in re.findall(r"\$VAR\[([^\]]+)\]", text))
    r.update(("expression", n) for n in re.findall(r"\$EXP\[([^\]]+)\]", text))
    return r


def needed_include_files(fuse):
    """The Fuse include files the player screens reach, following includes, variables and
    expressions (and the FuseDefaults includes they now use)."""
    d1080 = fuse / "1080i"
    where, bodies = {}, {}
    for path in d1080.glob("*.xml"):
        if path.name in PLAYER_WINDOWS:
            continue
        root = _parse(path).getroot()
        for el in root:
            if not isinstance(el.tag, str) or el.tag not in ("include", "variable", "expression"):
                continue
            name = el.get("name")
            if name:
                where[(el.tag, name)] = path.name
                bodies[(el.tag, name)] = etree.tostring(el, encoding="unicode")
    todo = set()
    for w in PLAYER_WINDOWS:
        todo |= _refs((d1080 / w).read_text(encoding="utf-8"))
    # control types reached through parameters: every FuseDefaults include may be used
    todo |= {("include", "FuseDefaults_" + t) for t in KODI_TYPES}
    seen, files = set(), {"Includes_Font.xml"}
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        if key[0] == "include~":
            rx = re.compile(key[1] + "$")
            todo |= {k for k in where if k[0] == "include" and rx.match(k[1])}
            continue
        if key[0] == "param":   # a parameter value that names an include
            if ("include", key[1]) in where:
                todo.add(("include", key[1]))
            continue
        if key in where:
            files.add(where[key])
            todo |= _refs(bodies[key])
    return files


# ----- Kozie -----------------------------------------------------------------------------------

def kozie_include_files():
    s = (KOZIE / "1080i" / "Includes.xml").read_text(encoding="utf-8")
    return re.findall(r'<include file="([^"]+)"\s*/>', s)


def renumber_kozie_strings(out):
    """Kozie's 31xxx text numbers move to 32xxx; Fuse keeps 31xxx."""
    po = out / "language" / "resource.language.en_gb" / "strings.po"
    s = po.read_text(encoding="utf-8")
    ids = set(int(x) for x in re.findall(r'msgctxt "#(\d+)"', s))
    if not ids or max(ids) + STRING_SHIFT > 32999:
        die("Kozie's text numbers no longer fit the shift")
    po.write_text(re.sub(r'msgctxt "#(\d+)"', lambda m: 'msgctxt "#%d"' % (int(m.group(1)) + STRING_SHIFT), s),
                  encoding="utf-8")
    pat = re.compile(r'(\$LOCALIZE\[|idloc="|label="|value="|<label>|<label2>|<hinttext>)(3[12]\d\d\d)(\]|"|<)')
    for path in (out / "1080i").glob("*.xml"):
        text = path.read_text(encoding="utf-8")
        new = pat.sub(lambda m: m.group(1) + (str(int(m.group(2)) + STRING_SHIFT)
                                              if int(m.group(2)) in ids else m.group(2)) + m.group(3), text)
        if new != text:
            path.write_text(new, encoding="utf-8")
    return ids


def check_no_overlap(fuse_files, fuse):
    kozie = set()
    for path in (OUT / "1080i").glob("*.xml"):
        kozie |= set(_defs(path)[1])
    fuse_defs = set()
    for name in fuse_files:
        fuse_defs |= set(_defs(fuse / "1080i" / name)[1])
    clash = kozie & fuse_defs
    if clash:
        die("Kozie and Arctic Fuse 3 both define: %s" % sorted(clash)[:10])


# ----- Joining ---------------------------------------------------------------------------------

def join(fuse):
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(KOZIE, OUT, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    d = OUT / "1080i"

    # 1. Kozie's include files get their own names.
    kozie_files = kozie_include_files()
    for name in kozie_files:
        (d / name).rename(d / ("Kozie_" + name))
    renumber_kozie_strings(OUT)

    # 2. Fuse's player screens and the include files they use.
    needed = needed_include_files(fuse)
    check_no_overlap(needed, fuse)
    for name in sorted(needed) + PLAYER_WINDOWS:
        if (d / name).exists() and name not in PLAYER_WINDOWS:
            die("file name clash: %s" % name)
        shutil.copyfile(fuse / "1080i" / name, d / name)
    fuse_inc = (fuse / "1080i" / "Includes.xml").read_text(encoding="utf-8")
    lines = []
    for m in re.finditer(r'<include file="([^"]+)"([^>]*)/>', fuse_inc):
        name, rest = m.group(1), m.group(2)
        if name in needed or name.startswith("Includes_Constants"):
            lines.append('    <include file="%s"%s/>' % (name, rest.rstrip() + " " if rest.strip() else ""))
            if name.startswith("Includes_Constants") and name not in needed:
                shutil.copyfile(fuse / "1080i" / name, d / name)
    # Includes SkinVariables writes for Fuse's own Home (ratings rows): Kozie has no such Home,
    # so they stay empty instead of filling the log with "invalid include".
    defined, used = set(), set()
    for path in d.glob("*.xml"):
        text = path.read_text(encoding="utf-8")
        defined |= set(re.findall(r'<include\s+name="([^"]+)"', text))
        if path.name in needed or path.name in PLAYER_WINDOWS:
            used |= {n for n in re.findall(r"<include(?:\s+condition=\"[^\"]*\")?>([^<$]+)</include>", text)}
            used |= set(re.findall(r'<include content="([^"$]+)"', text))
    missing = sorted(n for n in used - defined if n.startswith("skinvariables-"))
    (d / "Kozie_FuseFallbacks.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<includes>\n' + "".join(
            '    <include name="%s"><description>Kozie: not used</description></include>\n' % n for n in missing)
        + "</includes>\n", encoding="utf-8")
    lines.append('    <include file="Kozie_FuseFallbacks.xml"/>')
    lines += ['    <include file="Kozie_%s"/>' % n for n in kozie_files]
    (d / "Includes.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!-- Kozie Fuse: Arctic Fuse 3's player includes, then Kozie's (built by tools/fuse/make_fuse.py). -->\n"
        "<includes>\n" + "\n".join(lines) + "\n</includes>\n", encoding="utf-8")

    # 3. Fonts: Kozie's sets also carry Fuse's player fonts (Kozie's font13 wins).
    finc = d / "Includes_Font.xml"
    s = finc.read_text(encoding="utf-8")
    s2 = re.sub(r"\s*<font>\s*<name>font13</name>.*?</font>", "", s, count=1, flags=re.S)
    if s2 == s:
        die("Fuse's font13 not found")
    finc.write_text(s2, encoding="utf-8")
    font = d / "Font.xml"
    s = font.read_text(encoding="utf-8")
    parts = re.split(r"(</fontset>)", s)
    out = []
    for i, part in enumerate(parts):
        if part == "</fontset>":
            opening = re.findall(r"<fontset [^>]*>", parts[i - 1])[-1]
            extra = "\n        <include>Font_Default</include>\n"   # the skin's own Inter files
            out.append("        <!-- Arctic Fuse 3's player fonts -->" + extra + "    ")
        out.append(part)
    font.write_text("".join(out), encoding="utf-8")
    for f in (fuse / "fonts").iterdir():
        if not (OUT / "fonts" / f.name).exists():
            shutil.copyfile(f, OUT / "fonts" / f.name)

    # 4. Colors: Fuse's names, in Kozie's palette, next to Kozie's own.
    col = OUT / "colors" / "defaults.xml"
    s = col.read_text(encoding="utf-8")
    fuse_colors = (HERE / "fuse-colors.xml").read_text(encoding="utf-8")
    body = re.search(r"<colors>(.*)</colors>", fuse_colors, re.S).group(1)
    col.write_text(s.replace("</colors>", "    <!-- Arctic Fuse 3's player colors in Kozie's palette -->" + body + "</colors>"),
                   encoding="utf-8")

    # 5. Text: Fuse's English strings join Kozie's (renumbered) ones.
    po = OUT / "language" / "resource.language.en_gb" / "strings.po"
    fpo = (fuse / "language" / "resource.language.en_gb" / "strings.po").read_text(encoding="utf-8")
    entries = fpo[fpo.find('msgctxt "#'):]
    po.write_text(po.read_text(encoding="utf-8").rstrip() + "\n\n# Arctic Fuse 3 (player)\n\n" + entries,
                  encoding="utf-8")

    # 6. Pictures and helper files the player uses. Fuse ships every picture both loose and
    # packed in Textures.xbt; Kodi prefers the packed copy, so only the loose ones come along
    # (Kozie's pictures, and Kozie-cornered buttons below, then win).
    for f in (fuse / "media").rglob("*"):
        if f.is_dir() or f.name == "Textures.xbt":
            continue
        rel = f.relative_to(fuse / "media")
        dst = OUT / "media" / rel
        if dst.exists():
            continue
        if len(rel.parts) == 1 and f.name.startswith("Default"):
            continue   # Kodi's own icons stay Kozie's
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst)
    used = "\n".join((d / n).read_text(encoding="utf-8") for n in list(needed) + PLAYER_WINDOWS)
    for sub in sorted(set(re.findall(r"special://skin/extras/([A-Za-z0-9_]+)/", used))):
        if not (fuse / "extras" / sub).is_dir():
            continue
        if sub in ("backgrounds", "profiles"):   # big picture sets: only the ones the player uses
            for child in sorted(set(re.findall(r"special://skin/extras/%s/([A-Za-z0-9_]+)" % sub, used))):
                src = fuse / "extras" / sub / child
                if src.is_dir():
                    shutil.copytree(src, OUT / "extras" / sub / child, dirs_exist_ok=True)
                elif src.with_suffix(".jpg").exists() or src.with_suffix(".png").exists():
                    for f in src.parent.glob(child + ".*"):
                        (OUT / "extras" / sub).mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(f, OUT / "extras" / sub / f.name)
        else:
            shutil.copytree(fuse / "extras" / sub, OUT / "extras" / sub, dirs_exist_ok=True)
    if "special://skin/shortcuts/" in used:
        shutil.copytree(fuse / "shortcuts", OUT / "shortcuts", dirs_exist_ok=True)


def _rounded(size, radius, fill, ring=0, ring_alpha=255, extend_right=0):
    """A white rounded rectangle (drawn 4x larger, then scaled down for smooth edges)."""
    k = 4
    w, h = size
    big = Image.new("RGBA", ((w + extend_right) * k, h * k), (255, 255, 255, 0))
    d = ImageDraw.Draw(big)
    box = (0, 0, (w + extend_right) * k - 1, h * k - 1)
    d.rounded_rectangle(box, radius=radius * k, fill=(255, 255, 255, fill))
    if ring:
        d.rounded_rectangle(box, radius=radius * k, outline=(255, 255, 255, ring_alpha), width=ring * k)
    big = big.crop((0, 0, w * k, h * k))
    return big.resize((w, h), Image.LANCZOS)


def kozie_corners():
    """Fuse's pill-shaped buttons and rows get Kozie's corners: same picture sizes and slicing,
    so every control that uses them changes shape and nothing else."""
    common = OUT / "media" / "common"
    shapes = {
        "menu.png": dict(size=(280, 80), fill=255),
        "menu-focus-outlined.png": dict(size=(280, 80), fill=179, ring=2),
        "menu-outlined.png": dict(size=(280, 80), fill=128, ring=2),
        "menu_x.png": dict(size=(80, 80), fill=255, extend_right=80),
        "menu_x-focus-outlined.png": dict(size=(80, 80), fill=179, ring=2, extend_right=80),
    }
    for name, kw in shapes.items():
        if not (common / name).exists():
            die("Fuse's %s is missing; review kozie_corners" % name)
        with Image.open(common / name) as old:
            if old.size != kw["size"]:
                die("Fuse's %s changed size; review kozie_corners" % name)
        _rounded(radius=KOZIE_RADIUS, **kw).save(common / name)


def marker():
    (OUT / "1080i" / MARKER).write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!-- Kozie with Arctic Fuse 3's player. Kozie Helper reads this file's presence\n"
        "     (kodi.kozie_player): Kozie's own subtitle handling and player work stay off. -->\n"
        "<includes/>\n", encoding="utf-8")


def as_kozie():
    """The published Kozie: this build under Kozie's id, name and next version number, so Kodi
    updates boxes on Kozie to it and keeps their Kozie settings (same add-on id)."""
    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    shutil.copytree(OUT, RELEASE)
    p = RELEASE / "addon.xml"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'<addon id="[^"]+" name="[^"]+" version="[^"]+" provider-name="[^"]+">',
               '<addon id="skin.streamline" name="Kozie" version="%s" '
               'provider-name="Pixel Slasher, with Arctic Fuse 3 by jurialmunkey">' % KOZIE_RELEASE, s, count=1)
    s = re.sub(r"<summary[^>]*>.*?</summary>",
               '<summary lang="en_GB">Kozie: streaming-style home, with Arctic Fuse 3\'s player</summary>', s, flags=re.S)
    s = re.sub(r"<description[^>]*>.*?</description>",
               '<description lang="en_GB">Kozie is a streaming-style Kodi skin: rows of films and shows from '
               "TMDb Helper, title pages, My List and profiles. Since Kozie 2.7 the player, its subtitle and "
               "audio menus and subtitle search come from Arctic Fuse 3 by jurialmunkey. Licensed CC BY-NC-SA "
               "4.0 like Arctic Fuse 3; see LICENSE.txt for credits and changes.</description>", s, flags=re.S)
    s = s.replace("</description>", "</description>\n        <news>Kozie %s: Files opens in Theater, a "
                  "cinematic view of your USB drive, hard drive or network share: the video's still fills "
                  "the screen, with its quality, length and size, over a row of stills from the drive. "
                  "Since 2.7 the player, subtitles and subtitle search come from Arctic Fuse 3.</news>" % KOZIE_RELEASE, 1)
    p.write_text(s, encoding="utf-8")
    lic = RELEASE / "LICENSE.txt"
    lic.write_text(lic.read_text(encoding="utf-8").replace("Kozie Fuse\n", "Kozie (skin.streamline) %s\n" % KOZIE_RELEASE, 1),
                   encoding="utf-8")


def addon_xml(fuse):
    p = OUT / "addon.xml"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'<addon id="[^"]+" name="[^"]+" version="[^"]+" provider-name="[^"]+">',
               '<addon id="%s" name="%s" version="%s" provider-name="Ethicz, with Arctic Fuse 3 by jurialmunkey">'
               % (ID, NAME, VERSION), s, count=1)
    have = set(re.findall(r'<import addon="([^"]+)"', s))
    fuse_imports = re.findall(r'(<import addon="([^"]+)" version="[^"]+"\s*/>)',
                              (fuse / "addon.xml").read_text(encoding="utf-8"))
    add = [line for line, a in fuse_imports if a not in have and a not in DROP_IMPORTS]
    s = s.replace("    </requires>", "".join("        %s\n" % l for l in add) + "    </requires>")
    s = re.sub(r'(<import addon="%s" version=")[^"]+(")' % HELPER[0], r"\g<1>%s\g<2>" % HELPER[1], s)
    s = re.sub(r"<summary[^>]*>.*?</summary>",
               '<summary lang="en_GB">Kozie with Arctic Fuse 3\'s player</summary>', s, flags=re.S)
    s = re.sub(r"<description[^>]*>.*?</description>",
               '<description lang="en_GB">Kozie Fuse looks and works like Kozie, with the player, '
               "subtitle and audio menus from Arctic Fuse 3 by jurialmunkey. Licensed CC BY-NC-SA 4.0 "
               "like Arctic Fuse 3; see LICENSE.txt for credits and changes.</description>", s, flags=re.S)
    s = re.sub(r"<license>.*?</license>", "<license>CC BY-NC-SA 4.0</license>", s)
    s = re.sub(r"\s*<news>.*?</news>", "", s, flags=re.S)
    p.write_text(s, encoding="utf-8")


def overlay():
    if not OVERLAY.is_dir():
        return
    for src in OVERLAY.rglob("*"):
        if src.is_file():
            dst = OUT / src.relative_to(OVERLAY)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def credits(fuse):
    lic = OUT / "LICENSE.txt"
    kozie = lic.read_text(encoding="utf-8").strip()
    upstream = (fuse / "LICENSE.txt").read_text(encoding="utf-8").strip()
    lic.write_text(
        "Kozie Fuse\n"
        "Kozie's screens with the player from Arctic Fuse 3 (version %s) by jurialmunkey:\n"
        "https://github.com/jurialmunkey/skin.arctic.fuse.3\n\n"
        "Changes by Ethicz to Arctic Fuse 3's parts: only its player screens and the files they\n"
        "use are included; its control defaults became named includes; its colors use Kozie's\n"
        "palette. Everything else (Home, menus, pages, pop-ups) is Kozie by Ethicz.\n"
        "How it is built: tools/fuse/make_fuse.py in https://github.com/Ethicz/kozie-repo\n"
        "(branch source).\n\n"
        "Like Arctic Fuse 3, Kozie Fuse as a whole is licensed under the Creative Commons\n"
        "Attribution-NonCommercial-ShareAlike 4.0 International License:\n"
        "http://creativecommons.org/licenses/by-nc-sa/4.0/\n\n"
        "Arctic Fuse 3's own licence notice:\n%s\n\n"
        "Kozie's own notices:\n%s\n" % (UPSTREAM["version"], upstream, kozie),
        encoding="utf-8")


def main():
    data = fetch()
    with tempfile.TemporaryDirectory() as tmp:
        fuse = Path(tmp) / "fuse"
        unpack(data, fuse)
        rename_upstream(fuse)
        kozie_player_colors(fuse)
        kozie_player_look(fuse)
        defaults_to_includes(fuse)
        join(fuse)
        kozie_corners()
        kozie_player_look_files()
        marker()
        addon_xml(fuse)
        overlay()
        credits(fuse)
        as_kozie()
    kozie_version = re.search(r'<addon\b[^>]*\bversion="([^"]+)"', (KOZIE / "addon.xml").read_text()).group(1)
    print("built %s %s and Kozie %s (dist/skin.streamline): Kozie %s with the player from %s %s"
          % (ID, VERSION, KOZIE_RELEASE, kozie_version, UPSTREAM["id"], UPSTREAM["version"]))


if __name__ == "__main__":
    main()
