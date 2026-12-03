import re

import xbmc
import xbmcaddon
import xbmcgui

HDR_COLOUR = "[COLOR fff2b632]%s[/COLOR]"  # HDR / Dolby Vision stand out in gold


def badge(quality):
    """('4K' | '1080p' | '720p' | 'SD' | 'Original', '4k' | 'hd' | 'sd') from what the source says."""
    q = (quality or "").upper()
    if "2160" in q or "4K" in q or "UHD" in q:
        return "4K", "4k"
    m = re.search(r"(1080|720)", q)
    if m:
        return m.group(1) + "p", "hd"
    if re.search(r"(576|540|480|360)", q):
        return "SD", "sd"
    return "Original", "sd"


def size_text(size):
    if not size:
        return ""
    gb = size / 1e9
    return ("%.1f GB" % gb) if gb >= 1 else ("%d MB" % max(1, round(size / 1e6)))


def details(s):
    bits = [HDR_COLOUR % s.hdr] if s.hdr else []
    bits.extend(x for x in (s.audio, s.codec) if x)
    return "  ·  ".join(bits) or "Standard picture and sound"


def where(s):
    """(where it plays from, what kind of source) e.g. ('Premiumize', 'My Cloud')."""
    name = s.source or "Unknown source"
    if " • " in name:
        return tuple(name.split(" • ", 1))
    return name, ("Torrent" if s.stream_url.startswith("magnet:") else "Stream")


def item(s):
    label, level = badge(s.quality)
    place, kind = where(s)
    li = xbmcgui.ListItem(label=label, label2=s.title)
    li.setProperty("Kozie.Badge", level)
    li.setProperty("Kozie.Source", place)
    li.setProperty("Kozie.Kind", kind)
    li.setProperty("Kozie.Details", details(s))
    li.setProperty("Kozie.Size", size_text(s.size))
    li.setProperty("Kozie.Rights", s.rights)
    if s.poster:
        li.setArt({"poster": s.poster, "thumb": s.poster})
    return li


class Selector(xbmcgui.WindowXMLDialog):
    def __init__(self, *args, **kwargs):
        self.sources = kwargs["sources"]
        self.heading = kwargs["heading"]
        self.subheading = kwargs.get("subheading", "")
        self.poster = kwargs.get("poster", "")
        self.backdrop = kwargs.get("backdrop", "")
        self.logo = kwargs.get("logo", "")
        self.selected = -1

    def onInit(self):
        n = len(self.sources)
        self.setProperty("Kozie.Poster", self.poster)
        self.setProperty("Kozie.Backdrop", self.backdrop or self.poster)
        self.setProperty("Kozie.Logo", self.logo)
        self.getControl(101).setLabel(self.heading)
        count = "%d source%s  ·  best first" % (n, "" if n == 1 else "s")
        self.getControl(102).setLabel("  ·  ".join(x for x in (self.subheading, count) if x))
        self.getControl(50).addItems([item(s) for s in self.sources])
        self.setFocusId(50)

    def onClick(self, control):
        if control == 50:
            self.selected = self.getControl(50).getSelectedPosition()
            self.close()
        elif control == 103:
            self.close()

    def onAction(self, action):
        if action.getId() in (9, 10, 92):  # parent dir, previous menu, back
            self.close()


def _first(*labels):
    """First non-empty Kodi info label (art of the title she just pressed Play on)."""
    for label in labels:
        value = xbmc.getInfoLabel(label)
        if value:
            return value
    return ""


def title_art():
    """Poster, logo and featured artwork for the title being played: from the item she pressed Play on,
    or from TMDb Helper's details of the focused item."""
    tmdbh = "Window(Home).Property(TMDbHelper.ListItem.%s)"
    poster = _first("ListItem.Art(poster)", "ListItem.Art(tvshow.poster)", tmdbh % "base_poster", tmdbh % "Base_Poster")
    logo = _first("ListItem.Art(clearlogo)", "ListItem.Art(tvshow.clearlogo)", tmdbh % "base_clearlogo", tmdbh % "Base_Clearlogo")
    fanart = _first("ListItem.Art(fanart)", "ListItem.Art(tvshow.fanart)", tmdbh % "base_fanart", tmdbh % "Base_Fanart")
    return poster, logo, fanart


def choose(title, sources, subheading="", poster="", backdrop="", logo=""):
    """Index of the chosen source, or -1. Kozie's own window under the Kozie skin, else Kodi's list."""
    art_poster, art_logo, art_fanart = title_art()
    poster = poster or art_poster or next((s.poster for s in sources if s.poster), "")
    logo = logo or art_logo
    backdrop = backdrop or art_fanart
    if xbmc.getSkinDir() == "skin.streamline":
        try:
            w = Selector("KozieSources.xml", xbmcaddon.Addon("plugin.video.kozie").getAddonInfo("path"),
                         "Default", "1080i", sources=sources, heading=title, subheading=subheading,
                         poster=poster, backdrop=backdrop, logo=logo)
            w.doModal()
            idx = w.selected
            del w
            return idx
        except Exception:
            pass
    fallback = []
    for s in sources:
        li = item(s)
        li.setLabel("%s  ·  %s" % (li.getLabel(), li.getProperty("Kozie.Source")))
        li.setLabel2("  ·  ".join(x for x in (li.getProperty("Kozie.Size"), s.hdr, s.audio, s.codec) if x))
        fallback.append(li)
    return xbmcgui.Dialog().select(title, fallback, useDetails=True)
